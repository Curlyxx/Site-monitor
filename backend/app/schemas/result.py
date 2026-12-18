from datetime import datetime

from pydantic import BaseModel, ConfigDict


class CheckResultOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    ok: bool
    status_code: int | None
    latency_ms: int | None
    error: str | None
    checked_at: datetime


class MonitorStats(BaseModel):
    hours: int
    total_checks: int
    failed_checks: int
    uptime_percent: float | None
    avg_latency_ms: int | None