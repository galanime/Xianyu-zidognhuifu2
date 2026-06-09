from datetime import datetime

from pydantic import BaseModel


class HealthResponse(BaseModel):
    app_name: str
    status: str
    environment: str
    timestamp: datetime


class QuotaItem(BaseModel):
    key: str
    label: str
    used: float
    limit: float | None = None
    remaining: float | None = None
    unit: str


class SystemOverviewResponse(BaseModel):
    app_name: str
    environment: str
    status: str
    ai_provider: str
    automation_mode: str
    database_path: str
    vip_type: int
    vip_label: str
    quotas: list[QuotaItem]
