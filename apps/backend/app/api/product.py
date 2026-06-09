from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.schemas.product import ProductListResponse, ProductRefreshRequest, ProductRefreshResponse
from app.services.product_service import (
    ProductQuotaExceededError,
    ProductRefreshCooldownError,
    ProductService,
)

router = APIRouter()
service = ProductService()


@router.post("/refresh", response_model=ProductRefreshResponse)
def refresh_products(payload: ProductRefreshRequest) -> ProductRefreshResponse:
    try:
        items = service.refresh_products(payload)
    except ProductQuotaExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    except ProductRefreshCooldownError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    return ProductRefreshResponse(category=payload.category, total=len(items), items=items)


@router.get("/list", response_model=ProductListResponse)
def list_products(
    category: str | None = Query(default=None, description="按品类过滤"),
    limit: int = Query(default=50, ge=1, le=200, description="返回条数"),
    offset: int = Query(default=0, ge=0, description="分页偏移量"),
) -> ProductListResponse:
    result = service.list_products(category=category, limit=limit, offset=offset)
    return ProductListResponse(**result)
