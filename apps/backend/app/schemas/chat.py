from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


ChatStatus = Literal["on", "off"]


class ChatSwitchRequest(BaseModel):
    status: ChatStatus = Field(..., description="开启或关闭客服")
    time_range: str = Field(default="09:00-17:00", description="自动回复时间范围")


class ChatSwitchResponse(BaseModel):
    status: ChatStatus
    current_account: str
    time_range: str
    updated_at: datetime


class ChatRecordItem(BaseModel):
    id: int
    buyer_id: str
    question: str
    reply: str
    is_auto: int
    intent: str | None = None
    reason: str | None = None
    create_time: datetime


class ChatHistoryResponse(BaseModel):
    total: int
    items: list[ChatRecordItem]


class ChatOverviewResponse(BaseModel):
    enabled: bool
    current_account: str
    time_range: str
    recent_total: int
    automation_mode: str
    scheduled_hours: float
    daily_hour_limit: float
    reply_rule_total: int


class ChatMockMessageRequest(BaseModel):
    buyer_id: str = Field(..., description="买家 ID")
    question: str = Field(..., description="模拟收到的消息")


class ChatMockMessageResponse(BaseModel):
    buyer_id: str
    question: str
    intent: str
    reply: str
    is_auto: int
    reason: str
    create_time: datetime


class ReplyRuleCreateRequest(BaseModel):
    name: str = Field(..., description="规则名称")
    intent: str = Field(default="general", description="命中的意图")
    trigger_keyword: str = Field(..., description="触发关键词")
    reply_template: str = Field(..., description="回复模板")
    enabled: int = Field(default=1, ge=0, le=1, description="是否启用")


class ReplyRuleItem(BaseModel):
    id: int
    name: str
    intent: str
    trigger_keyword: str
    reply_template: str
    enabled: int
    create_time: datetime


class ReplyRuleListResponse(BaseModel):
    total: int
    items: list[ReplyRuleItem]
