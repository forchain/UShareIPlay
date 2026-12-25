import asyncio
import sys
import time

from ushareiplay.adapters.outbound.persistence.db_manager import DatabaseManager
from ushareiplay.adapters.outbound.system.config_loader import (
    ConfigLoader,
    LocalConfigOverrideRejected,
)
from ushareiplay.bootstrap.container import AppContainer
from ushareiplay.modules.shared.config import ConfigError

# 重启策略：Appium / 设备掉线时，服务根本起不来。2026-12-10 的停机就是这么来的：
# 旧策略 10 次重试之间没有任何等待，1 秒内全部烧完就退出进程；进程退出后没有
# 守护再拉起它，Appium 50 分钟后恢复了也没人知道，于是停机 50 分钟。
# 现在起不来就退避重试，一直等到服务真的回来（上限 SERVICE_UNAVAILABLE_WINDOW_SECONDS）。
RESTART_BACKOFF_SECONDS = 30
MAX_RESTART_BACKOFF_SECONDS = 300
SERVICE_UNAVAILABLE_WINDOW_SECONDS = 7200


class ServiceUnavailable(Exception):
    """启动阶段失败（Appium / 设备不可达）：等基础设施回来再重试。"""


async def init_db():
    db_manager = DatabaseManager()
    await db_manager.init()


async def close_db():
    db_manager = DatabaseManager()
    await db_manager.close()


async def run_app():
    config = ConfigLoader.load_config()
    await init_db()
    app = None
    try:
        try:
            app = AppContainer(config)
            # 设备 I/O 不在构造函数里：显式启动驱动与应用，失败交给外层重试循环
            app.start_up()
        except (ConfigError, LocalConfigOverrideRejected):
            # 配置错误重试也不会好：让外层当场退出
            raise
        except Exception as e:
            # 起不来 = Appium / 设备不可用：可恢复，交给外层退避重试
            raise ServiceUnavailable(str(e)) from e
        return await app.start_monitoring()
    finally:
        if app is not None:
            await app.shutdown()


async def main() -> int:
    run_count = 0
    unavailable_since = None
    backoff = RESTART_BACKOFF_SECONDS
    exit_code = 1
    while run_count <= 9:
        try:
            res = await run_app()
        except (ConfigError, LocalConfigOverrideRejected) as e:
            # 配置错误重试也不会好：直接退出，别让 systemd / docker 当成正常停止。
            print(f"[main]Configuration error, refusing to start: {e}")
            sys.exit(2)
        except ServiceUnavailable as e:
            if unavailable_since is None:
                unavailable_since = time.monotonic()
            elif time.monotonic() - unavailable_since >= SERVICE_UNAVAILABLE_WINDOW_SECONDS:
                print(
                    f"[main]Service unavailable for {SERVICE_UNAVAILABLE_WINDOW_SECONDS}s, exit."
                )
                break
            print(f"[main]Service unavailable ({e}), retry in {backoff}s")
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, MAX_RESTART_BACKOFF_SECONDS)
            continue
        except Exception as e:
            run_count += 1
            print(f"[main]App crashed ({e}), restarting... {run_count}")
            continue
        # 服务真的起来了：新一轮掉线重新开始计时
        unavailable_since = None
        backoff = RESTART_BACKOFF_SECONDS
        if res:
            print("[main]App stopped by user, exit.")
            exit_code = 0
            break
        run_count += 1
        print(f"[main]App restarting... {run_count}")
    else:
        print("[main]App error too many times, exit.")

    await close_db()
    return exit_code


def run():
    if hasattr(sys.stdin, "reconfigure"):
        try:
            sys.stdin.reconfigure(errors="replace")
        except Exception:
            pass
    sys.exit(asyncio.run(main()))


if __name__ == "__main__":
    run()
