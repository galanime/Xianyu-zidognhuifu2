from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


CopyStyle = Literal["plain", "traffic", "professional"]


class CopyGenerateRequest(BaseModel):
    keyword: str = Field(..., description="商品关键词")
    style: CopyStyle = Field(default="plain", description="文案风格")
    price: float = Field(default=0, description="商品价格")
    condition: str = Field(default="个人闲置", description="成色或使用说明")
    details: str = Field(default="", description="商品补充信息")


class CopyCandidate(BaseModel):
    title: str
    detail: str


class CopyRecordItem(BaseModel):
    id: int
    keyword: str
    style: CopyStyle
    title_content: str
    detail_content: str
    create_time: datetime


class CopyGenerateResponse(BaseModel):
    keyword: str
    style: CopyStyle
    candidates: list[CopyCandidate]
    suggestions: list[str]
    generated_at: datetime


class CopyHistoryResponse(BaseModel):
    total: int
    items: list[CopyRecordItem]
