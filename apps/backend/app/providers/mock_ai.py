from __future__ import annotations

from datetime import datetime

from app.schemas.copy import CopyGenerateRequest


class MockAIProvider:
    def generate_copy(self, payload: CopyGenerateRequest) -> dict:
        keyword = payload.keyword.strip()
        base_price = int(payload.price) if payload.price else 0
        style_hint = {
            "plain": "个人闲置，描述真实",
            "traffic": "高曝光引流，突出性价比",
            "professional": "信息完整，表达靠谱专业",
        }[payload.style]
        return {
            "candidates": [
                {
                    "title": f"{keyword}｜{payload.condition}｜{base_price}元可小刀",
                    "detail": f"{keyword}，{payload.condition}。{style_hint}，支持私聊咨询，默认按实际情况说明。",
                },
                {
                    "title": f"自用{keyword}转让｜成色在线｜诚心出",
                    "detail": f"个人自用闲置 {keyword}，价格参考 {base_price} 元，{payload.details or '细节可私聊'}，适合看重性价比的买家。",
                },
                {
                    "title": f"{keyword}清理出｜同城优先｜描述如实",
                    "detail": f"家中闲置整理出 {keyword}，{payload.condition}，无夸大宣传，支持正常沟通，避免违禁词与营销感过强表达。",
                },
            ],
            "suggestions": [
                "标题保留‘闲置/自用/转让’等 C2C 语义。",
                "详情页优先写清成色、配件、交易方式和是否包邮。",
                "避免夸张承诺和平台敏感词，保持真实口语化表达。",
            ],
            "generated_at": datetime.now(),
        }
