from __future__ import annotations

from datetime import datetime

from fastapi import APIRouter

from app.core.settings import settings
from app.db.database import (
    CHAT_HOURS_KEY,
    COPY_QUOTA_KEY,
    DB_PATH,
    PRODUCT_QUOTA_KEY,
    ensure_daily_quotas,
    get_connection,
    get_state,
    get_vip_type,
)
from app.schemas.system import HealthResponse, QuotaItem, SystemOverviewResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    return HealthResponse(
        app_name=settings.app_name,
        status="ok",
        environment=settings.app_env,
        timestamp=datetime.now(),
    )


@router.get("/overview", response_model=SystemOverviewResponse)
def overview() -> SystemOverviewResponse:
    with get_connection() as connection:
        ensure_daily_quotas(connection)
        vip_type = get_vip_type(connection)
        product_used = float(get_state(connection, PRODUCT_QUOTA_KEY, "0") or 0)
        copy_used = float(get_state(connection, COPY_QUOTA_KEY, "0") or 0)
        chat_hours_used = float(get_state(connection, CHAT_HOURS_KEY, "0") or 0)

    is_paid = vip_type > 0
    product_limit = None if is_paid else 10
    copy_limit = None if is_paid else 5
    chat_limit = 24 if is_paid else 8
    quotas = [
        QuotaItem(
            key="product",
            label="选品条数",
            used=product_used,
            limit=product_limit,
            remaining=None if product_limit is None else max(0, product_limit - product_used),
            unit="条/日",
        ),
        QuotaItem(
            key="copy",
            label="文案生成",
            used=copy_used,
            limit=copy_limit,
            remaining=None if copy_limit is None else max(0, copy_limit - copy_used),
            unit="次/日",
        ),
        QuotaItem(
            key="chat",
            label="自动客服时长",
            used=chat_hours_used,
            limit=chat_limit,
            remaining=max(0, chat_limit - chat_hours_used),
            unit="小时/日",
        ),
    ]

    return SystemOverviewResponse(
        app_name=settings.app_name,
        environment=settings.app_env,
        status="ok",
        ai_provider=settings.ai_provider,
        automation_mode=settings.automation_mode,
        database_path=str(DB_PATH),
        vip_type=vip_type,
        vip_label="VIP" if is_paid else "免费版",
        quotas=quotas,
    )
