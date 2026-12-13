"""run32 P4 独立黑盒探针。

只通过命令层的公开接缝取证：用公开的 `PlaybackResult.as_response()` 生成
结果形状，再用公开的 `DispatchCommand.execute()` 执行，观察
「尝试次数 / sleep / command.retry 事件 / WARNING / 用户可见渲染」是否变化。

同一份探针分别在候选构建（fix/run32-playlist-reject-no-retry）与修复前
基线（origin/main = 6fe4c3a）上运行：
- 候选：REJECTED 不重试、不 sleep、无 WARNING；
- 修复前：REJECTED 被当瞬时失败重试一次并打 WARNING（原症状复现）。

输出行格式：PASS|CASE|... / FAIL|CASE|... / OBS|CASE|...
"""

import asyncio
import logging
from contextlib import asynccontextmanager, contextmanager
from types import SimpleNamespace

from ushareiplay.adapters.outbound.appium.soul.message_dispatch import MessageDispatch
from ushareiplay.modules.command.use_cases import DispatchCommand
from ushareiplay.modules.playback.domain import PlaybackResult, PlaybackStatus
from ushareiplay.modules.shared.roles import RolePolicy

REJECT_REASON = "Macaron 正在播放歌单，请等待"


class FakeRuntime:
    def __init__(self):
        self.events = []
        self.sessions = []

    def emit(self, event, *, ctx):
        self.events.append((event, ctx))

    def event_names(self):
        return [name for name, _ in self.events]

    @asynccontextmanager
    async def ui_session(self, reason):
        self.sessions.append(reason)
        yield


class FakeClock:
    def __init__(self):
        self.sleeps = []

    def now(self):
        raise NotImplementedError

    async def sleep(self, seconds):
        self.sleeps.append(seconds)


class FakeUsers:
    def __init__(self, level=0):
        self.level = level

    async def get_or_create(self, username):
        return SimpleNamespace(level=self.level)


class FakeSilence:
    def __init__(self):
        self.calls = []

    @contextmanager
    def __call__(self, enabled):
        self.calls.append(enabled)
        yield


class Executable:
    def __init__(self, *results):
        self.results = list(results)
        self.calls = []

    async def process(self, message_info, parameters):
        self.calls.append(tuple(parameters))
        return self.results.pop(0)


class ListHandler(logging.Handler):
    def __init__(self):
        super().__init__(level=logging.WARNING)
        self.records = []

    def emit(self, record):
        self.records.append(record)


def _policy():
    return RolePolicy(
        {
            "room_owner": "Joyer",
            "admin_users": ["Outlaw"],
            "system_users": ["Timer"],
        }
    )


def _message(nickname="Timer", silent=True):
    return SimpleNamespace(
        nickname=nickname, content=":playlist", silent=silent, sleep_exempt=False
    )


def _info(retry=True):
    return {
        "prefix": "playlist",
        "parameters": [],
        "level": 0,
        "error_template": "Failed to play playlist, because {error}",
        "response_template": "{playlist}",
        "retry": retry,
    }


class FakeSoulHandler:
    """仅记录出站公屏消息，用来观察静默是否生效。"""

    class logger:
        records = []

        @classmethod
        def info(cls, message):
            cls.records.append(message)

    def __init__(self):
        self.sent = []
        FakeSoulHandler.logger.records = []

    def send_message(self, message):
        self.sent.append(message)


async def _dispatch(results, *, retry=True, silent=True):
    runtime = FakeRuntime()
    clock = FakeClock()
    silence = FakeSilence()
    command = Executable(*results)
    handler = ListHandler()
    logger = logging.getLogger("DispatchCommand")
    logger.addHandler(handler)
    logger.setLevel(logging.WARNING)
    try:
        use_case = DispatchCommand(
            policy=_policy(),
            catalogue=None,
            users=FakeUsers(),
            runtime=runtime,
            clock=clock,
            silence=silence,
        )
        rendered = await use_case.execute(command, _message(silent=silent), _info(retry))
    finally:
        logger.removeHandler(handler)
    warnings = [r.getMessage() for r in handler.records if r.levelno == logging.WARNING]
    return {
        "calls": len(command.calls),
        "sleeps": clock.sleeps,
        "retry_events": runtime.event_names().count("command.retry"),
        "warnings": warnings,
        "rendered": rendered,
        "events": runtime.event_names(),
        "silence_calls": silence.calls,
    }


def _report(case, ok, detail):
    print(f"{'PASS' if ok else 'FAIL'}|{case}|{detail}")


async def main():
    # C1 公开结果契约：REJECTED 携带非重试标记。
    rejected = PlaybackResult(
        status=PlaybackStatus.REJECTED, error=REJECT_REASON
    ).as_response()
    print(f"OBS|C1_rejected_shape|{rejected!r}")
    _report(
        "C1_rejected_shape",
        rejected.get("rejected") is True and rejected.get("error") == REJECT_REASON,
        f"rejected={rejected!r}",
    )

    # C2 FAILED（瞬时失败）保持可重试形状。
    failed = PlaybackResult(status=PlaybackStatus.FAILED, error="boom").as_response()
    print(f"OBS|C2_failed_shape|{failed!r}")
    _report(
        "C2_failed_shape",
        failed == {"error": "boom"},
        f"failed={failed!r}",
    )

    # C3 STARTED 正常渲染契约不回退。
    started = PlaybackResult(
        status=PlaybackStatus.STARTED, playlist="小酌旋律"
    ).as_response()
    print(f"OBS|C3_started_shape|{started!r}")
    _report(
        "C3_started_shape",
        "error" not in started and started.get("playlist") == "小酌旋律",
        f"started={started!r}",
    )

    # C4 核心：REJECTED + retry=true 不得重试 / sleep / 打 WARNING，且用户仍看到守护原因。
    c4 = await _dispatch([dict(rejected), dict(rejected)])
    print(f"OBS|C4_rejected_dispatch|{c4!r}")
    _report(
        "C4_rejected_not_retried",
        c4["calls"] == 1
        and c4["sleeps"] == []
        and c4["retry_events"] == 0
        and c4["warnings"] == []
        and REJECT_REASON in (c4["rendered"] or ""),
        f"calls={c4['calls']} sleeps={c4['sleeps']} retry_events={c4['retry_events']} "
        f"warnings={c4['warnings']} rendered={c4['rendered']!r}",
    )

    # C5 防过度修复：真正的瞬时失败仍重试一次。
    c5 = await _dispatch([{"error": "boom"}, {"message": "ok"}])
    print(f"OBS|C5_transient_dispatch|{c5!r}")
    _report(
        "C5_transient_still_retried",
        c5["calls"] == 2 and c5["sleeps"] == [0.5] and c5["retry_events"] == 1,
        f"calls={c5['calls']} sleeps={c5['sleeps']} retry_events={c5['retry_events']}",
    )

    # C6 #584 operator 让位短路不回退。
    c6 = await _dispatch([{"deferred": "operator_pending"}])
    print(f"OBS|C6_operator_deferred|{c6!r}")
    _report(
        "C6_operator_deferred_not_retried",
        c6["calls"] == 1 and c6["retry_events"] == 0 and c6["rendered"] is None,
        f"calls={c6['calls']} retry_events={c6['retry_events']} rendered={c6['rendered']!r}",
    )

    # C7 对照：retry=false 时拒绝只执行一次（与 C4 区分，只看 retry 开关）。
    c7 = await _dispatch([dict(rejected)], retry=False)
    print(f"OBS|C7_rejected_retry_disabled|{c7!r}")
    _report(
        "C7_rejected_retry_disabled",
        c7["calls"] == 1 and c7["retry_events"] == 0,
        f"calls={c7['calls']} retry_events={c7['retry_events']}",
    )

    # C8 用户可见面：静默命令执行期间静音上下文仍为 True（修复未改动静默开关）。
    c8 = await _dispatch([dict(rejected), dict(rejected)], silent=True)
    print(f"OBS|C8_rejected_silent_context|{c8!r}")
    _report(
        "C8_rejected_silent_context",
        c8["silence_calls"] == [True],
        f"silence_calls={c8['silence_calls']} rendered={c8['rendered']!r}",
    )

    # C9 用户可见面：rejected 渲染文本经真实 MessageDispatch.send_screen_message
    #    在 silent=True 时被抑制、不广播；silent=False 对照才会发出。
    soul = FakeSoulHandler()
    dispatch = MessageDispatch(handler=soul)
    rendered = c4["rendered"]
    dispatch.send_screen_message(rendered, silent=True)
    suppressed_ok = soul.sent == [] and any(
        "Silent command suppressed screen message" in m
        for m in FakeSoulHandler.logger.records
    )
    print(f"OBS|C9_silent_suppression|sent={soul.sent!r} logs={FakeSoulHandler.logger.records!r}")
    soul_broadcast = FakeSoulHandler()
    dispatch2 = MessageDispatch(handler=soul_broadcast)
    dispatch2.send_screen_message(rendered, silent=False)
    control_ok = soul_broadcast.sent == [rendered]
    print(f"OBS|C9_control_broadcast|sent={soul_broadcast.sent!r}")
    _report(
        "C9_silent_not_broadcast",
        suppressed_ok and control_ok,
        f"suppressed_sent={soul.sent!r} control_sent={soul_broadcast.sent!r}",
    )


if __name__ == "__main__":
    asyncio.run(main())
