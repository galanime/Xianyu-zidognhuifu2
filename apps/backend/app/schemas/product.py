from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ProductRefreshRequest(BaseModel):
    category: str = Field(..., description="闲鱼品类名称")
    keyword_filter: str = Field(default="", description="自然语言筛选条件")


class ProductItem(BaseModel):
    id: int | None = None
    category: str
    title: str
    price: float
    sell_count: int
    compete_level: str
    score_label: str
    ai_suggest: str
    update_time: datetime


class ProductRefreshResponse(BaseModel):
    category: str
    total: int
    items: list[ProductItem]


class ProductListResponse(BaseModel):
    items: list[ProductItem]
    total: int
