from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, model_validator

class MonitorCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    url: HttpUrl
    interval_seconds: int = Field(default=300, ge=60, le=86400)
    

class MonitorUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    url: HttpUrl | None = None
    interval_seconds: int | None = Field(default=None, ge=60, le=86400)
    is_active: bool | None = None

    @model_validator(mode="after")
    def reject_nulls(self):
        if any(getattr(self, f) is None for f in self.model_fields_set):
            raise ValueError("Fields cannot be null")
        return self
    
class MonitorOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    url: str
    interval_seconds: int
    is_active: bool
    is_up: bool | None
    last_checked_at: datetime | None
    created_at: datetime