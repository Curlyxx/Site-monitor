from arq.connections import RedisSettings

from app.core.config import settings


async def check_monitor(ctx, monitor_id: int):
    # Placeholder: later this loads the monitor, runs the check and saves a Result
    print(f"checking monitor {monitor_id}")


async def startup(ctx):
    # Open shared resources here (httpx client, DB session factory)
    pass


async def shutdown(ctx):
    pass


class WorkerSettings:
    functions = [check_monitor]
    on_startup = startup
    on_shutdown = shutdown
    redis_settings = RedisSettings.from_dsn(settings.REDIS_URL)