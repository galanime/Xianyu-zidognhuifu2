from __future__ import annotations

from datetime import datetime

from app.db.database import (
    PRODUCT_QUOTA_KEY,
    cooldown_key_for_category,
    ensure_daily_quotas,
    get_connection,
    get_state,
    get_vip_type,
    increment_state,
    set_state,
)
from app.schemas.product import ProductItem, ProductRefreshRequest


FREE_PRODUCT_LIMIT = 10
PAID_PRODUCT_LIMIT = None
CATEGORY_REFRESH_COOLDOWN_SECONDS = 600


class ProductQuotaExceededError(Exception):
    pass


class ProductRefreshCooldownError(Exception):
    pass


class ProductService:
    def refresh_products(self, payload: ProductRefreshRequest) -> list[ProductItem]:
        keyword_filter = payload.keyword_filter.strip()
        items = self._build_demo_items(payload.category)
        filtered_items = self._apply_keyword_filter(items, keyword_filter)

        with get_connection() as connection:
            ensure_daily_quotas(connection)
            vip_type = get_vip_type(connection)
            product_limit = PAID_PRODUCT_LIMIT if vip_type > 0 else FREE_PRODUCT_LIMIT
            product_used = float(get_state(connection, PRODUCT_QUOTA_KEY, "0") or 0)
            category_cooldown_key = cooldown_key_for_category(payload.category)
            last_refresh_at = get_state(connection, category_cooldown_key, "")

            if product_limit is not None and product_used + len(filtered_items) > product_limit:
                raise ProductQuotaExceededError("免费版每日最多刷新 10 条选品结果，请升级 VIP 后继续使用。")

            if last_refresh_at:
                last_time = datetime.fromisoformat(last_refresh_at)
                elapsed = (datetime.now() - last_time).total_seconds()
                if elapsed < CATEGORY_REFRESH_COOLDOWN_SECONDS:
                    wait_seconds = int(CATEGORY_REFRESH_COOLDOWN_SECONDS - elapsed)
                    raise ProductRefreshCooldownError(
                        f"同一品类刷新过于频繁，请约 {wait_seconds} 秒后再试。"
                    )

            connection.execute("DELETE FROM product_data WHERE category = ?", (payload.category,))
            for item in filtered_items:
                connection.execute(
                    """
                    INSERT INTO product_data (category, title, price, sell_count, compete_level, score_label, ai_suggest, update_time)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        payload.category,
                        item.title,
                        item.price,
                        item.sell_count,
                        item.compete_level,
                        item.score_label,
                        item.ai_suggest,
                        item.update_time.isoformat(),
                    ),
                )

            increment_state(connection, PRODUCT_QUOTA_KEY, float(len(filtered_items)))
            set_state(connection, category_cooldown_key, datetime.now().isoformat())

        return filtered_items

    def list_products(self, category: str | None = None, limit: int = 50, offset: int = 0) -> dict:
        filters = []
        params: list[object] = []
        if category:
            filters.append("category = ?")
            params.append(category)

        where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""

        with get_connection() as connection:
            total = connection.execute(
                f"SELECT COUNT(*) FROM product_data {where_clause}",
                params,
            ).fetchone()[0]
            rows = connection.execute(
                f"""
                SELECT id, category, title, price, sell_count, compete_level, score_label, ai_suggest, update_time
                FROM product_data
                {where_clause}
                ORDER BY update_time DESC, id DESC
                LIMIT ? OFFSET ?
                """,
                [*params, limit, offset],
            ).fetchall()

        items = [ProductItem(**dict(row)) for row in rows]
        return {"total": total, "items": items}

    def _build_demo_items(self, category: str) -> list[ProductItem]:
        now = datetime.now()
        return [
            ProductItem(
                category=category,
                title=f"{category} 样例商品 A｜低竞争高周转",
                price=59.9,
                sell_count=37,
                compete_level="低竞争",
                score_label="推荐",
                ai_suggest="推荐：需求稳定、利润空间尚可、卖家密度较低，适合小规模试卖。",
                update_time=now,
            ),
            ProductItem(
                category=category,
                title=f"{category} 样例商品 B｜利润尚可",
                price=88.0,
                sell_count=18,
                compete_level="中竞争",
                score_label="观望",
                ai_suggest="观望：存在成交，但同类供给较多，需要更细分的差异化卖点。",
                update_time=now,
            ),
            ProductItem(
                category=category,
                title=f"{category} 样例商品 C｜流量拥挤",
                price=129.0,
                sell_count=9,
                compete_level="高竞争",
                score_label="避雷",
                ai_suggest="避雷：竞争过强，价格带拥挤，新手切入后可能转化压力偏大。",
                update_time=now,
            ),
            ProductItem(
                category=category,
                title=f"{category} 样例商品 D｜高客单礼品向",
                price=199.0,
                sell_count=14,
                compete_level="中竞争",
                score_label="推荐",
                ai_suggest="推荐：客单价较高，礼品或品牌溢价属性明显，可尝试高质量图文策略。",
                update_time=now,
            ),
        ]

    def _apply_keyword_filter(self, items: list[ProductItem], keyword_filter: str) -> list[ProductItem]:
        if not keyword_filter:
            return items

        terms = [term for term in keyword_filter.replace("，", " ").split() if term]
        filtered = []
        for item in items:
            searchable = " ".join([
                item.category,
                item.title,
                item.compete_level,
                item.score_label,
                item.ai_suggest,
                str(item.price),
            ])
            if all(term.lower() in searchable.lower() for term in terms):
                filtered.append(item)

        return filtered or items[:2]
