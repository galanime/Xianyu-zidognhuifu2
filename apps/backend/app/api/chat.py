from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.schemas.chat import (
    ChatHistoryResponse,
    ChatMockMessageRequest,
    ChatMockMessageResponse,
    ChatOverviewResponse,
    ChatSwitchRequest,
    ChatSwitchResponse,
    ReplyRuleCreateRequest,
    ReplyRuleItem,
    ReplyRuleListResponse,
)
from app.services.chat_service import ChatQuotaExceededError, ChatService

router = APIRouter()
service = ChatService()


@router.post("/switch", response_model=ChatSwitchResponse)
def switch_chat(payload: ChatSwitchRequest) -> ChatSwitchResponse:
    try:
        result = service.switch(payload)
    except ChatQuotaExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    return ChatSwitchResponse(**result)


@router.get("/history", response_model=ChatHistoryResponse)
def list_chat_history(
    buyer_id: str | None = Query(default=None, description="按买家 ID 过滤"),
    keyword: str | None = Query(default=None, description="按问题或回复关键词搜索"),
    limit: int = Query(default=50, ge=1, le=200, description="返回条数"),
    offset: int = Query(default=0, ge=0, description="分页偏移量"),
) -> ChatHistoryResponse:
    result = service.list_history(
        buyer_id=buyer_id,
        keyword=keyword,
        limit=limit,
        offset=offset,
    )
    return ChatHistoryResponse(**result)


@router.get("/overview", response_model=ChatOverviewResponse)
def get_chat_overview() -> ChatOverviewResponse:
    result = service.overview()
    return ChatOverviewResponse(**result)


@router.post("/mock-message", response_model=ChatMockMessageResponse)
def mock_receive_message(payload: ChatMockMessageRequest) -> ChatMockMessageResponse:
    result = service.mock_receive_message(payload.buyer_id, payload.question)
    return ChatMockMessageResponse(**result)


@router.get("/reply-rules", response_model=ReplyRuleListResponse)
def list_reply_rules() -> ReplyRuleListResponse:
    result = service.list_reply_rules()
    return ReplyRuleListResponse(**result)


@router.post("/reply-rules", response_model=ReplyRuleItem)
def create_reply_rule(payload: ReplyRuleCreateRequest) -> ReplyRuleItem:
    result = service.create_reply_rule(payload)
    return ReplyRuleItem(**result)
