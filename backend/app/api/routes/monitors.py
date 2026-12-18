from fastapi import APIRouter, HTTPException, status
from sqlalchemy import func, select
from app.core.config import settings


from app.api.deps import CurrentUser, DbSession
from app.models import Monitor
from app.schemas.monitor import MonitorCreate, MonitorOut, MonitorUpdate
from app.services.ssrf import UnsafeURL, validate_public_url

router = APIRouter()


async def get_owned_monitor(db: DbSession, user: CurrentUser, monitor_id: int) -> Monitor:
    # The user_id filter is the IDOR protection: someone else's monitor is a 404
    result = await db.execute(
        select(Monitor).where(Monitor.id == monitor_id, Monitor.user_id == user.id)
    )
    monitor = result.scalar_one_or_none()
    if monitor is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Monitor not found")
    return monitor


async def _safe_url(url: str) -> str:
    try:
        return await validate_public_url(url)
    except UnsafeURL as e:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_CONTENT, str(e))


@router.get("", response_model=list[MonitorOut])
async def list_monitors(db: DbSession, user: CurrentUser):
    result = await db.execute(
        select(Monitor).where(Monitor.user_id == user.id).order_by(Monitor.id)
    )
    return result.scalars().all()


@router.post("", response_model=MonitorOut, status_code=status.HTTP_201_CREATED)
async def create_monitor(data: MonitorCreate, db: DbSession, user: CurrentUser):
    count = await db.scalar(
        select(func.count()).select_from(Monitor).where(Monitor.user_id == user.id)
    )
    if count >= settings.MAX_MONITORS_PER_USER:
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            f"Monitor limit reached ({settings.MAX_MONITORS_PER_USER})",
        )
    
    monitor = Monitor(
        user_id=user.id,
        name=data.name,
        url=await _safe_url(str(data.url)),
        interval_seconds=data.interval_seconds,
    )
    db.add(monitor)
    await db.commit()
    await db.refresh(monitor)
    return monitor


@router.get("/{monitor_id}", response_model=MonitorOut)
async def get_monitor(monitor_id: int, db: DbSession, user: CurrentUser):
    return await get_owned_monitor(db, user, monitor_id)


@router.patch("/{monitor_id}", response_model=MonitorOut)
async def update_monitor(
    monitor_id: int, data: MonitorUpdate, db: DbSession, user: CurrentUser
):
    monitor = await get_owned_monitor(db, user, monitor_id)
    changes = data.model_dump(exclude_unset=True)
    if "url" in changes:
        changes["url"] = await _safe_url(str(changes["url"]))
    for field, value in changes.items():
        setattr(monitor, field, value)
    await db.commit()
    await db.refresh(monitor)
    return monitor


@router.delete("/{monitor_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_monitor(monitor_id: int, db: DbSession, user: CurrentUser):
    monitor = await get_owned_monitor(db, user, monitor_id)
    await db.delete(monitor)
    await db.commit()