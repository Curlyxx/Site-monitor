from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Query
from sqlalchemy import func, select

from app.api.deps import CurrentUser, DbSession
from app.api.routes.monitors import get_owned_monitor
from app.models import CheckResult
from app.schemas.result import CheckResultOut, MonitorStats

router = APIRouter()


@router.get("/{monitor_id}/results", response_model=list[CheckResultOut])
async def list_results(
    monitor_id: int,
    db: DbSession,
    user: CurrentUser,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    await get_owned_monitor(db, user, monitor_id)  # IDOR protection
    query = (
        select(CheckResult)
        .where(CheckResult.monitor_id == monitor_id)
        .order_by(CheckResult.checked_at.desc())
        .limit(limit)
        .offset(offset)
    )
    return (await db.scalars(query)).all()


@router.get("/{monitor_id}/stats", response_model=MonitorStats)
async def get_stats(
    monitor_id: int,
    db: DbSession,
    user: CurrentUser,
    hours: int = Query(24, ge=1, le=720),
):
    await get_owned_monitor(db, user, monitor_id)
    since = datetime.now(timezone.utc) - timedelta(hours=hours)
    query = select(
        func.count(),
        func.count().filter(CheckResult.ok.is_(False)),
        func.avg(CheckResult.latency_ms),
    ).where(CheckResult.monitor_id == monitor_id, CheckResult.checked_at >= since)
    total, failed, latency = (await db.execute(query)).one()

    return MonitorStats(
        hours=hours,
        total_checks=total,
        failed_checks=failed,
        uptime_percent=round((total - failed) * 100 / total, 2) if total else None,
        avg_latency_ms=round(latency) if latency is not None else None,
    )