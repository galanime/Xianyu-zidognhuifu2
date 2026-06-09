from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from app.schemas.copy import CopyGenerateRequest, CopyGenerateResponse, CopyHistoryResponse
from app.services.copy_service import CopyQuotaExceededError, CopyService

router = APIRouter()
service = CopyService()


@router.post("/generate", response_model=CopyGenerateResponse)
def generate_copy(payload: CopyGenerateRequest) -> CopyGenerateResponse:
    try:
        result = service.generate_copy(payload)
    except CopyQuotaExceededError as exc:
        raise HTTPException(status_code=429, detail=str(exc)) from exc
    return CopyGenerateResponse(
        keyword=payload.keyword,
        style=payload.style,
        candidates=result["candidates"],
        suggestions=result["suggestions"],
        generated_at=result["generated_at"],
    )


@router.get("/history", response_model=CopyHistoryResponse)
def list_copy_history(
    keyword: str | None = Query(default=None, description="按关键词过滤"),
    limit: int = Query(default=50, ge=1, le=200, description="返回条数"),
    offset: int = Query(default=0, ge=0, description="分页偏移量"),
) -> CopyHistoryResponse:
    result = service.list_history(keyword=keyword, limit=limit, offset=offset)
    return CopyHistoryResponse(**result)
