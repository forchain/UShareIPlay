import functools
import time
import traceback
from selenium.common.exceptions import (
    InvalidSessionIdException,
    WebDriverException
)
from urllib3.exceptions import (
    HTTPError as Urllib3HTTPError,
    TimeoutError as Urllib3TimeoutError,
)


def _get_driver_recovery_context(owner):
    context = getattr(owner, "driver_recovery_context", None)
    if context is not None:
        return context
    nested_owner = getattr(owner, "owner", None)
    if nested_owner is not None:
        return getattr(nested_owner, "driver_recovery_context", None)
    return None


def with_driver_recovery(func=None, *, retry: bool = True, op: str = "read"):
    """
    装饰器：统一处理driver失效异常
    
    使用方式：
        @with_driver_recovery
        def some_read_method(self):
            ...

        @with_driver_recovery(retry=False, op="write")
        def some_method(self):
            self.driver.do_something()
    
    功能：
        - 捕获 InvalidSessionIdException 和相关异常
        - 触发 controller.reinitialize_driver() 重建driver
        - 恢复成功后是否重试由策略控制：
          - 读操作（默认）：允许重试一次
          - 写操作（推荐）：默认不自动重试，避免重复副作用
    """

    def decorator(f):
        @functools.wraps(f)
        def wrapper(self, *args, **kwargs):
            call_started_at = time.monotonic()
            try:
                return f(self, *args, **kwargs)
            except (InvalidSessionIdException, WebDriverException, Urllib3HTTPError) as e:
                context = _get_driver_recovery_context(self)
                if context is None:
                    return None
                detected_at = time.monotonic()
                blocked_s = round(detected_at - call_started_at, 3)
                if isinstance(e, Urllib3TimeoutError):
                    try:
                        context.emit(
                            "driver.request_timeout",
                            level="WARNING",
                            ctx={"method": f.__name__, "op": op, "elapsed_s": blocked_s},
                        )
                    except Exception:
                        pass

                dispatch_s = round(time.monotonic() - detected_at, 3)
                ok = False
                try:
                    ok = bool(context.reinitialize_driver(
                        trigger_method=f.__name__,
                        op=op,
                        blocked_seconds=blocked_s,
                    ))
                except Exception:
                    ok = False

                try:
                    if ok:
                        context.emit(
                            "recovery.reinitialized",
                            ctx={
                                "method": f.__name__,
                                "op": op,
                                "retry": retry,
                                "blocked_s": blocked_s,
                                "dispatch_s": dispatch_s,
                                "elapsed_s": round(time.monotonic() - call_started_at, 3),
                            },
                        )
                except Exception:
                    pass

                if not ok:
                    try:
                        context.emit(
                            "recovery.failed",
                            level="ERROR",
                            ctx={
                                "method": f.__name__,
                                "op": op,
                                "error": str(e),
                                "blocked_s": blocked_s,
                                "dispatch_s": dispatch_s,
                                "elapsed_s": round(time.monotonic() - call_started_at, 3),
                            },
                        )
                    except Exception:
                        pass
                    return None

                if not retry:
                    try:
                        context.emit(
                            "recovery.no_retry",
                            ctx={"method": f.__name__, "op": op},
                        )
                    except Exception:
                        pass
                    return None

                try:
                    context.emit(
                        "recovery.retry",
                        ctx={"method": f.__name__, "op": op},
                    )
                except Exception:
                    pass

                try:
                    return f(self, *args, **kwargs)
                except Exception:
                    try:
                        context.emit(
                            "recovery.retry_failed",
                            level="ERROR",
                            ctx={"method": f.__name__, "op": op, "error": traceback.format_exc()},
                        )
                    except Exception:
                        pass
                    return None

        return wrapper

    if func is None:
        return decorator
    return decorator(func)
