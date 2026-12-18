from arq import cron, func as arq_func
from arq.connections import RedisSettings
from sqlalchemy import func, or_, select

from app.core.config import settings
from app.core.database import SessionLocal
from app.models import Monitor
from app.services.checker import check_monitor_url


async def check_monitor(ctx, monitor_id: int) -> None:
    async with SessionLocal() as db:
        monitor = await db.get(Monitor, monitor_id)
        if monitor is None or not monitor.is_active:  # deleted or paused meanwhile
            return
        await check_monitor_url(db, monitor)


async def enqueue_due_monitors(ctx) -> None:
    interval = func.make_interval(0, 0, 0, 0, 0, 0, Monitor.interval_seconds - 5)
    query = select(Monitor.id).where(
        Monitor.is_active.is_(True),
        or_(
            Monitor.last_checked_at.is_(None),
            Monitor.last_checked_at + interval <= func.now(),
        ),
    )
    async with SessionLocal() as db:
        ids = (await db.scalars(query)).all()

    for monitor_id in ids:
        # Same _job_id = not queued twice while one is pending or running
        await ctx["redis"].enqueue_job(
            "check_monitor", monitor_id, _job_id=f"check:{monitor_id}"
        )


class WorkerSettings:
    redis_settings = RedisSettings.from_dsn(str(settings.REDIS_URL))
    # keep_result=0: a stored result would block the next job with the same id
    functions = [arq_func(check_monitor, keep_result=0, max_tries=1)]
    cron_jobs = [
        cron(enqueue_due_monitors, second=set(range(0, 60, 10)), run_at_startup=True)
    ]
    max_jobs = 20
    job_timeout = 30