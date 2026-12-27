"""The driver factory must never reuse a bridge pointed at a different Appium host."""
from unittest.mock import patch

from appium.webdriver.appium_connection import AppiumConnection

from ushareiplay.bootstrap.container import AppContainer
from ushareiplay.modules.shared.config import ConfigView


class FakeBridge:
    def __init__(self, target_host, target_port, bridge_port=41234):
        self.target_host = target_host
        self.target_port = int(target_port)
        self.bridge_host = "127.0.0.1"
        self.bridge_port = bridge_port
        self.is_running = True
        self.stop_called = False

    def stop(self):
        self.stop_called = True
        self.is_running = False


class FakeExecutor:
    def __init__(self):
        self._url = "http://127.0.0.1:4723"
        self.keep_alive = True

    def close(self):
        pass


class FakeDriver:
    def __init__(self):
        self.updated_settings = []
        self.command_executor = FakeExecutor()

    def update_settings(self, settings):
        self.updated_settings.append(settings)


def _controller(appium_host, appium_port, **appium_extra):
    controller = AppContainer.__new__(AppContainer)
    controller.config = ConfigView({
        "device": {
            "platform_name": "Android",
            "platform_version": "13",
            "name": "pixel",
            "automation_name": "UiAutomator2",
            "no_reset": True,
        },
        "soul": {"package_name": "cn.soulapp.android", "chat_activity": ".MainActivity"},
        "appium": {"host": appium_host, "port": appium_port, **appium_extra},
    })
    controller.logger = None
    controller._network_bridge = None
    controller._last_init_error_sig = None
    controller._suppressed_init_errors = 0
    return controller


def _patch_driver_remote(monkeypatch):
    captured = {}

    def fake_remote(command_executor, options=None):
        captured["url"] = (
            command_executor._url
            if isinstance(command_executor, AppiumConnection)
            else command_executor
        )
        captured["executor"] = command_executor
        return FakeDriver()

    monkeypatch.setattr(
        "ushareiplay.bootstrap.container.webdriver.Remote", fake_remote
    )
    monkeypatch.delenv("APPIUM_HOST", raising=False)
    monkeypatch.delenv("APPIUM_PORT", raising=False)
    return captured


def _assert_bounded_http_timeout(executor, expected_seconds):
    assert isinstance(executor, AppiumConnection)
    args = executor._init_args_for_pool_manager
    assert args["retries"] is False
    timeout = args["timeout"]
    assert timeout.total == expected_seconds
    assert timeout.connect_timeout == expected_seconds
    assert timeout.read_timeout == expected_seconds


def test_init_driver_reuses_bridge_when_target_matches(monkeypatch):
    controller = _controller("192.168.8.103", 4723)
    bridge = FakeBridge("192.168.8.103", 4723, bridge_port=41234)
    controller._network_bridge = bridge
    captured = _patch_driver_remote(monkeypatch)

    with patch("ushareiplay.bootstrap.container.ensure_appium_endpoint") as mock_ensure:
        controller._init_driver()

    mock_ensure.assert_not_called()
    assert bridge.stop_called is False
    assert captured["url"] == "http://127.0.0.1:41234"


def test_init_driver_discards_bridge_pointing_at_another_host(monkeypatch):
    controller = _controller("192.168.8.108", 4723)
    stale = FakeBridge("192.168.8.103", 4723, bridge_port=41234)
    controller._network_bridge = stale
    captured = _patch_driver_remote(monkeypatch)

    fresh = FakeBridge("192.168.8.108", 4723, bridge_port=43999)
    with patch(
        "ushareiplay.bootstrap.container.ensure_appium_endpoint",
        return_value=("127.0.0.1", 43999, fresh),
    ) as mock_ensure:
        controller._init_driver()

    mock_ensure.assert_called_once()
    assert stale.stop_called is True
    assert controller._network_bridge is fresh
    assert captured["url"] == "http://127.0.0.1:43999"


def test_init_driver_discards_bridge_pointing_at_another_port(monkeypatch):
    controller = _controller("192.168.8.103", 4724)
    stale = FakeBridge("192.168.8.103", 4723, bridge_port=41234)
    controller._network_bridge = stale
    captured = _patch_driver_remote(monkeypatch)

    fresh = FakeBridge("192.168.8.103", 4724, bridge_port=43999)
    with patch(
        "ushareiplay.bootstrap.container.ensure_appium_endpoint",
        return_value=("127.0.0.1", 43999, fresh),
    ):
        controller._init_driver()

    assert stale.stop_called is True
    assert captured["url"] == "http://127.0.0.1:43999"


def test_init_driver_widens_adb_exec_timeout(monkeypatch):
    """Appium 单条 adb 命令上限从默认 20s 放宽到 60s。

    12-12 23:06 对 Tailscale 设备的一次 getprop 在 20s 超时，uiautomator2 抛
    uncaughtException 让 Appium 进程退出（停摆约 1 小时）。#570 已负责启动退避；
    这里补的是客户端侧能力，让慢链路不再撞上 20s 硬上限。
    """
    controller = _controller("192.168.8.103", 4723)
    captured = {}

    def fake_remote(command_executor, options=None):
        captured["caps"] = options.to_capabilities()
        return FakeDriver()

    monkeypatch.setattr(
        "ushareiplay.bootstrap.container.webdriver.Remote", fake_remote
    )
    monkeypatch.delenv("APPIUM_HOST", raising=False)
    monkeypatch.delenv("APPIUM_PORT", raising=False)

    with patch(
        "ushareiplay.bootstrap.container.ensure_appium_endpoint",
        return_value=("127.0.0.1", 4723, None),
    ):
        controller._init_driver()

    assert captured["caps"]["appium:adbExecTimeout"] == 60000


def _init_driver_with_fake_remote(monkeypatch, controller):
    drivers = []

    def fake_remote(command_executor, options=None):
        driver = FakeDriver()
        drivers.append(driver)
        return driver

    monkeypatch.setattr(
        "ushareiplay.bootstrap.container.webdriver.Remote", fake_remote
    )
    monkeypatch.delenv("APPIUM_HOST", raising=False)
    monkeypatch.delenv("APPIUM_PORT", raising=False)
    with patch(
        "ushareiplay.bootstrap.container.ensure_appium_endpoint",
        return_value=("127.0.0.1", 4723, None),
    ):
        controller._init_driver()
    return drivers[0]


def test_init_driver_bounds_http_requests_by_default(monkeypatch):
    controller = _controller("192.168.8.103", 4723)

    driver = _init_driver_with_fake_remote(monkeypatch, controller)

    executor = driver.command_executor
    assert isinstance(executor, AppiumConnection)
    assert executor._url == "http://127.0.0.1:4723"
    assert executor.keep_alive is True
    _assert_bounded_http_timeout(executor, 90.0)


def test_init_driver_honours_configured_http_timeout(monkeypatch):
    controller = _controller("192.168.8.103", 4723, http_timeout=45)

    driver = _init_driver_with_fake_remote(monkeypatch, controller)

    _assert_bounded_http_timeout(driver.command_executor, 45.0)


def test_init_driver_bounds_session_creation_request(monkeypatch):
    """webdriver.Remote 的会话创建也是一次 WebDriver 读请求，须受 http_timeout 约束。"""
    controller = _controller("192.168.8.103", 4723)
    captured = _patch_driver_remote(monkeypatch)

    with patch(
        "ushareiplay.bootstrap.container.ensure_appium_endpoint",
        return_value=("127.0.0.1", 4723, None),
    ):
        controller._init_driver()

    executor = captured["executor"]
    assert isinstance(executor, AppiumConnection)
    assert executor._url == "http://127.0.0.1:4723"
    assert executor.keep_alive is True
    _assert_bounded_http_timeout(executor, 90.0)


def test_reinitialize_applies_bounded_http_timeout_to_rebuilt_driver(monkeypatch):
    """reinit 通过同一 _init_driver 工厂重建 driver，新 driver 仍须有界。"""
    from ushareiplay.adapters.outbound.appium.driver_lifecycle import DriverLifecycle

    controller = _controller("192.168.8.103", 4723)
    captured = _patch_driver_remote(monkeypatch)
    controller.driver_lifecycle = DriverLifecycle(
        factory=lambda: controller._init_driver(),
        obs=None,
        sleep=lambda _s: None,
    )
    with patch(
        "ushareiplay.bootstrap.container.ensure_appium_endpoint",
        return_value=("127.0.0.1", 4723, None),
    ):
        initial = controller._init_driver()
        controller.driver_lifecycle._driver = initial
        assert controller.reinitialize_driver() is True

    rebuilt = controller.driver
    assert rebuilt is not initial
    assert captured["executor"]._url == "http://127.0.0.1:4723"
    _assert_bounded_http_timeout(rebuilt.command_executor, 90.0)
