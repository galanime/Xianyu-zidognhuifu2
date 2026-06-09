from __future__ import annotations

from datetime import datetime

from app.core.settings import settings
from app.db.database import (
    CHAT_HOURS_KEY,
    ensure_daily_quotas,
    get_connection,
    get_state,
    get_vip_type,
    increment_state,
    set_state,
)
from app.schemas.chat import ChatSwitchRequest


FREE_CHAT_HOUR_LIMIT = 8.0
PAID_CHAT_HOUR_LIMIT = 24.0
AUTO_REPLY_MIN_INTERVAL_SECONDS = 60
SENSITIVE_TERMS = ["微信", "加我", "转账", "线下", "私下交易"]
INTENT_RULES = {
    "shipping": ["发货", "包邮", "快递", "多久发"],
    "bargain": ["便宜", "最低", "少点", "刀", "优惠"],
    "delivery": ["多久到", "几天到", "什么时候到"],
    "condition": ["成色", "瑕疵", "使用痕迹", "几成新"],
    "after_sales": ["售后", "退货", "退款", "问题"],
}
DEFAULT_REPLIES = {
    "shipping": "一般当天安排发货，具体以聊天确认时间为准。",
    "bargain": "价格已经尽量压低了，诚心要的话可以小刀一点。",
    "delivery": "正常情况下会尽快发出，具体到达时间要看快递线路。",
    "condition": "商品成色会如实说明，细节也可以继续问我。",
    "after_sales": "签收后如有明显问题请第一时间联系，我会积极沟通处理。",
    "general": "已收到你的消息，我先帮你记录一下，稍后给你更准确回复。",
}


class ChatQuotaExceededError(Exception):
    pass


class ChatService:
    def switch(self, payload: ChatSwitchRequest) -> dict:
        with get_connection() as connection:
            ensure_daily_quotas(connection)
            vip_type = get_vip_type(connection)
            hour_limit = PAID_CHAT_HOUR_LIMIT if vip_type > 0 else FREE_CHAT_HOUR_LIMIT
            current_hours = float(get_state(connection, CHAT_HOURS_KEY, "0") or 0)
            current_status = get_state(connection, "chat_enabled", "off")

            if payload.status == "on" and current_status != "on" and current_hours >= hour_limit:
                raise ChatQuotaExceededError("免费版自动客服时长已达上限，请升级 VIP 后继续使用。")

            reply = "AI 客服已开启" if payload.status == "on" else "AI 客服已关闭"
            set_state(connection, "chat_enabled", payload.status)
            set_state(connection, "chat_time_range", payload.time_range)
            set_state(connection, "current_account", settings.default_account)
            if payload.status == "on" and current_status != "on":
                increment_state(connection, CHAT_HOURS_KEY, 1)

            connection.execute(
                """
                INSERT INTO chat_record (buyer_id, question, reply, is_auto, intent, reason, create_time)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    "system",
                    f"switch:{payload.status}",
                    reply,
                    1,
                    "system",
                    "客服状态切换",
                    datetime.now().isoformat(),
                ),
            )
        return {
            "status": payload.status,
            "current_account": settings.default_account,
            "time_range": payload.time_range,
            "updated_at": datetime.now(),
        }

    def list_history(
        self,
        buyer_id: str | None = None,
        keyword: str | None = None,
        limit: int = 50,
        offset: int = 0,
    ) -> dict:
        filters = []
        params: list[object] = []

        if buyer_id:
            filters.append("buyer_id = ?")
            params.append(buyer_id)

        if keyword:
            filters.append("(question LIKE ? OR reply LIKE ?)")
            like_keyword = f"%{keyword}%"
            params.extend([like_keyword, like_keyword])

        where_clause = f"WHERE {' AND '.join(filters)}" if filters else ""

        with get_connection() as connection:
            total = connection.execute(
                f"SELECT COUNT(*) FROM chat_record {where_clause}",
                params,
            ).fetchone()[0]
            rows = connection.execute(
                f"""
                SELECT id, buyer_id, question, reply, is_auto, intent, reason, create_time
                FROM chat_record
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

    def overview(self) -> dict:
        with get_connection() as connection:
            ensure_daily_quotas(connection)
            enabled = get_state(connection, "chat_enabled", "off") == "on"
            current_account = get_state(connection, "current_account", settings.default_account)
            time_range = get_state(connection, "chat_time_range", "09:00-17:00")
            reply_rule_total = connection.execute(
                "SELECT COUNT(*) FROM reply_rule WHERE enabled = 1"
            ).fetchone()[0]
            recent_total = connection.execute(
                "SELECT COUNT(*) FROM chat_record"
            ).fetchone()[0]
            vip_type = get_vip_type(connection)
            daily_hour_limit = PAID_CHAT_HOUR_LIMIT if vip_type > 0 else FREE_CHAT_HOUR_LIMIT
            scheduled_hours = float(get_state(connection, CHAT_HOURS_KEY, "0") or 0)

        return {
            "enabled": enabled,
            "current_account": current_account,
            "time_range": time_range,
            "recent_total": recent_total,
            "automation_mode": settings.automation_mode,
            "scheduled_hours": scheduled_hours,
            "daily_hour_limit": daily_hour_limit,
            "reply_rule_total": reply_rule_total,
        }

    def create_reply_rule(self, payload) -> dict:
        with get_connection() as connection:
            cursor = connection.execute(
                """
                INSERT INTO reply_rule (name, intent, trigger_keyword, reply_template, enabled)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    payload.name,
                    payload.intent,
                    payload.trigger_keyword,
                    payload.reply_template,
                    payload.enabled,
                ),
            )
            row = connection.execute(
                "SELECT id, name, intent, trigger_keyword, reply_template, enabled, create_time FROM reply_rule WHERE id = ?",
                (cursor.lastrowid,),
            ).fetchone()
        return dict(row)

    def list_reply_rules(self) -> dict:
        with get_connection() as connection:
            total = connection.execute("SELECT COUNT(*) FROM reply_rule").fetchone()[0]
            rows = connection.execute(
                """
                SELECT id, name, intent, trigger_keyword, reply_template, enabled, create_time
                FROM reply_rule
                ORDER BY enabled DESC, id DESC
                """
            ).fetchall()
        return {"total": total, "items": [dict(row) for row in rows]}

    def mock_receive_message(self, buyer_id: str, question: str) -> dict:
        with get_connection() as connection:
            ensure_daily_quotas(connection)
            enabled = get_state(connection, "chat_enabled", "off") == "on"
            time_range = get_state(connection, "chat_time_range", "09:00-17:00")
            vip_type = get_vip_type(connection)
            hour_limit = PAID_CHAT_HOUR_LIMIT if vip_type > 0 else FREE_CHAT_HOUR_LIMIT
            current_hours = float(get_state(connection, CHAT_HOURS_KEY, "0") or 0)
            last_reply_at = get_state(connection, "chat_last_reply_at", "")

            intent = self._detect_intent(question)
            risk_reason = self._risk_reason(question)
            if not enabled:
                reason = "客服当前处于关闭状态，需人工处理。"
                is_auto = 0
                reply = "需人工处理：客服当前未开启。"
            elif current_hours >= hour_limit:
                reason = "今日自动客服时长已达上限，需人工处理。"
                is_auto = 0
                reply = "需人工处理：今日自动客服时长已达上限。"
            elif not self._is_within_time_range(time_range):
                reason = f"当前不在自动回复时段（{time_range}），需人工处理。"
                is_auto = 0
                reply = "需人工处理：当前不在自动回复时段。"
            elif risk_reason:
                reason = risk_reason
                is_auto = 0
                reply = "需人工处理：检测到敏感或高风险内容。"
            elif last_reply_at and (datetime.now() - datetime.fromisoformat(last_reply_at)).total_seconds() < AUTO_REPLY_MIN_INTERVAL_SECONDS:
                reason = "最近 1 分钟内已自动回复过，触发节流，需人工处理。"
                is_auto = 0
                reply = "需人工处理：自动回复节流生效。"
            else:
                reason = f"命中意图：{intent}，按规则自动回复。"
                is_auto = 1
                reply = self._resolve_reply(intent, question)
                set_state(connection, "chat_last_reply_at", datetime.now().isoformat())

            connection.execute(
                """
                INSERT INTO chat_record (buyer_id, question, reply, is_auto, intent, reason, create_time)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    buyer_id,
                    question,
                    reply,
                    is_auto,
                    intent,
                    reason,
                    datetime.now().isoformat(),
                ),
            )

        return {
            "buyer_id": buyer_id,
            "question": question,
            "intent": intent,
            "reply": reply,
            "is_auto": is_auto,
            "reason": reason,
            "create_time": datetime.now(),
        }

    def _detect_intent(self, question: str) -> str:
        for intent, keywords in INTENT_RULES.items():
            if any(keyword in question for keyword in keywords):
                return intent
        return "general"

    def _risk_reason(self, question: str) -> str | None:
        for term in SENSITIVE_TERMS:
            if term in question:
                return f"命中敏感词：{term}，需人工接管。"
        return None

    def _resolve_reply(self, intent: str, question: str) -> str:
        with get_connection() as connection:
            rows = connection.execute(
                """
                SELECT intent, trigger_keyword, reply_template
                FROM reply_rule
                WHERE enabled = 1
                ORDER BY id DESC
                """
            ).fetchall()

        for row in rows:
            if row["intent"] == intent and row["trigger_keyword"] in question:
                return str(row["reply_template"])

        return DEFAULT_REPLIES.get(intent, DEFAULT_REPLIES["general"])

    def _is_within_time_range(self, time_range: str) -> bool:
        try:
            start_text, end_text = [part.strip() for part in time_range.split("-", 1)]
            start_time = datetime.strptime(start_text, "%H:%M").time()
            end_time = datetime.strptime(end_text, "%H:%M").time()
            now_time = datetime.now().time()
        except ValueError:
            return True

        if start_time <= end_time:
            return start_time <= now_time <= end_time
        return now_time >= start_time or now_time <= end_time
