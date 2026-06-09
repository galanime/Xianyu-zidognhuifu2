from __future__ import annotations

from datetime import datetime

from app.db.database import (
    COPY_QUOTA_KEY,
    ensure_daily_quotas,
    get_connection,
    get_state,
    get_vip_type,
    increment_state,
)
from app.providers.mock_ai import MockAIProvider
from app.schemas.copy import CopyGenerateRequest


FREE_COPY_LIMIT = 5
PAID_COPY_LIMIT = None
BANNED_TERMS = ["绝对正品", "全网最低", "稳赚", "秒出", "保赚"]


class CopyQuotaExceededError(Exception):
    pass


class CopyService:
    def __init__(self) -> None:
        self.provider = MockAIProvider()

    def generate_copy(self, payload: CopyGenerateRequest) -> dict:
        with get_connection() as connection:
            ensure_daily_quotas(connection)
            vip_type = get_vip_type(connection)
            copy_limit = PAID_COPY_LIMIT if vip_type > 0 else FREE_COPY_LIMIT
            copy_used = float(get_state(connection, COPY_QUOTA_KEY, "0") or 0)
            if copy_limit is not None and copy_used + 1 > copy_limit:
                raise CopyQuotaExceededError("免费版每日最多生成 5 次文案，请升级 VIP 后继续使用。")

            result = self.provider.generate_copy(payload)
            result["candidates"] = [self._sanitize_candidate(candidate) for candidate in result["candidates"]]
            result["suggestions"] = self._sanitize_suggestions(result["suggestions"])

            for candidate in result["candidates"]:
                connection.execute(
                    """
                    INSERT INTO copy_record (keyword, style, title_content, detail_content, create_time)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    (
                        payload.keyword,
                        payload.style,
                        candidate["title"],
                        candidate["detail"],
                        datetime.now().isoformat(),
                    ),
                )

            increment_state(connection, COPY_QUOTA_KEY, 1)
        return result

    def list_history(self, keyword: str | None = None, limit: int = 50, offset: int = 0) -> dict:
        filters = []
        params: list[object] = []
        if keyword:
            filters.append("keyword LIKE ?")
            params.append(f"%{keyword}%")

        where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""

        with get_connection() as connection:
            total = connection.execute(
                f"SELECT COUNT(*) FROM copy_record {where_clause}",
                params,
            ).fetchone()[0]
            rows = connection.execute(
                f"""
                SELECT id, keyword, style, title_content, detail_content, create_time
                FROM copy_record
                {where_clause}
                ORDER BY create_time DESC, id DESC
                LIMIT ? OFFSET ?
                """,
                [*params, limit, offset],
            ).fetchall()

        return {
            "total": total,
            "items": [dict(row) for row in rows],
        }

    def _sanitize_candidate(self, candidate: dict) -> dict:
        return {
            "title": self._strip_banned_terms(candidate["title"]),
            "detail": self._strip_banned_terms(candidate["detail"]),
        }

    def _sanitize_suggestions(self, suggestions: list[str]) -> list[str]:
        return [self._strip_banned_terms(suggestion) for suggestion in suggestions]

    def _strip_banned_terms(self, text: str) -> str:
        sanitized = text
        for term in BANNED_TERMS:
            sanitized = sanitized.replace(term, "")
        return sanitized.strip()
