import sys
import tempfile
import unittest
from pathlib import Path

from fastapi.testclient import TestClient

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.db import database
from app.main import app


class ApiTestCase(unittest.TestCase):
    def setUp(self) -> None:
        self.original_db_path = database.DB_PATH
        self.temp_dir = tempfile.TemporaryDirectory()
        database.DB_PATH = Path(self.temp_dir.name) / "test.sqlite3"
        database.init_db()
        self.client_cm = TestClient(app)
        self.client = self.client_cm.__enter__()

    def tearDown(self) -> None:
        self.client_cm.__exit__(None, None, None)
        database.DB_PATH = self.original_db_path
        self.temp_dir.cleanup()

    def test_system_endpoints(self) -> None:
        health = self.client.get("/api/system/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["status"], "ok")

        overview = self.client.get("/api/system/overview")
        self.assertEqual(overview.status_code, 200)
        payload = overview.json()
        self.assertEqual(payload["vip_label"], "免费版")
        self.assertEqual(len(payload["quotas"]), 3)

    def test_product_refresh_and_list(self) -> None:
        response = self.client.post(
            "/api/product/refresh",
            json={"category": "数码配件", "keyword_filter": "推荐"},
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertGreaterEqual(payload["total"], 1)
        self.assertIn("score_label", payload["items"][0])
        self.assertEqual(payload["items"][0]["category"], "数码配件")

        listing = self.client.get("/api/product/list", params={"category": "数码配件"})
        self.assertEqual(listing.status_code, 200)
        self.assertGreaterEqual(listing.json()["total"], 1)

        cooldown = self.client.post(
            "/api/product/refresh",
            json={"category": "数码配件", "keyword_filter": "推荐"},
        )
        self.assertEqual(cooldown.status_code, 429)

    def test_copy_generate_and_history(self) -> None:
        response = self.client.post(
            "/api/copy/generate",
            json={
                "keyword": "iPhone 手机壳",
                "style": "plain",
                "price": 39,
                "condition": "九成新",
                "details": "支持同城面交",
            },
        )
        self.assertEqual(response.status_code, 200)
        payload = response.json()
        self.assertEqual(len(payload["candidates"]), 3)
        self.assertGreaterEqual(len(payload["suggestions"]), 1)

        history = self.client.get("/api/copy/history", params={"keyword": "iPhone"})
        self.assertEqual(history.status_code, 200)
        self.assertGreaterEqual(history.json()["total"], 3)

    def test_chat_endpoints_and_mock_message(self) -> None:
        closed_message = self.client.post(
            "/api/chat/mock-message",
            json={"buyer_id": "buyer-001", "question": "什么时候发货？"},
        )
        self.assertEqual(closed_message.status_code, 200)
        self.assertEqual(closed_message.json()["is_auto"], 0)

        switch = self.client.post(
            "/api/chat/switch",
            json={"status": "on", "time_range": "00:00-23:59"},
        )
        self.assertEqual(switch.status_code, 200)
        self.assertEqual(switch.json()["status"], "on")

        switch_again = self.client.post(
            "/api/chat/switch",
            json={"status": "on", "time_range": "00:00-23:59"},
        )
        self.assertEqual(switch_again.status_code, 200)

        overview = self.client.get("/api/chat/overview")
        self.assertEqual(overview.status_code, 200)
        self.assertTrue(overview.json()["enabled"])
        self.assertEqual(overview.json()["scheduled_hours"], 1)

        safe_message = self.client.post(
            "/api/chat/mock-message",
            json={"buyer_id": "buyer-001", "question": "什么时候发货？"},
        )
        self.assertEqual(safe_message.status_code, 200)
        self.assertEqual(safe_message.json()["is_auto"], 1)

        risky_message = self.client.post(
            "/api/chat/mock-message",
            json={"buyer_id": "buyer-002", "question": "加我微信线下交易可以吗？"},
        )
        self.assertEqual(risky_message.status_code, 200)
        self.assertEqual(risky_message.json()["is_auto"], 0)

        throttled_message = self.client.post(
            "/api/chat/mock-message",
            json={"buyer_id": "buyer-003", "question": "多久发货？"},
        )
        self.assertEqual(throttled_message.status_code, 200)
        self.assertEqual(throttled_message.json()["is_auto"], 0)

        history = self.client.get("/api/chat/history")
        self.assertEqual(history.status_code, 200)
        self.assertGreaterEqual(history.json()["total"], 5)

    def test_reply_rule_crud(self) -> None:
        initial = self.client.get("/api/chat/reply-rules")
        self.assertEqual(initial.status_code, 200)
        initial_total = initial.json()["total"]

        created = self.client.post(
            "/api/chat/reply-rules",
            json={
                "name": "同城交易说明",
                "intent": "general",
                "trigger_keyword": "同城",
                "reply_template": "支持同城当面交易，时间地点可以私聊确认。",
                "enabled": 1,
            },
        )
        self.assertEqual(created.status_code, 200)
        self.assertEqual(created.json()["name"], "同城交易说明")

        listing = self.client.get("/api/chat/reply-rules")
        self.assertEqual(listing.status_code, 200)
        self.assertEqual(listing.json()["total"], initial_total + 1)


if __name__ == "__main__":
    unittest.main()
