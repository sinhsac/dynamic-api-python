import json
import unittest

from dynamic_api import DynamicApiClient, DynamicApiError


class DynamicApiClientTest(unittest.TestCase):
    def test_login_and_collection_crud_with_project(self) -> None:
        calls = []

        def mock_transport(method, url, headers, body, timeout):
            calls.append((method, url, headers, body))
            if url.endswith("/login"):
                return 200, {}, json.dumps({"token": "jwt_py_123", "user": {"username": "alice"}})
            if "/data/orders" in url:
                return 200, {}, json.dumps({"data": [{"id": "o1"}], "total": 1})
            return 404, {}, json.dumps({"error": "Not found"})

        client = DynamicApiClient(
            "https://hotrogiaiphapso.info/",
            project_id="shop",
            transport=mock_transport,
        )
        res = client.login("alice", "Secret123")
        self.assertEqual(res["token"], "jwt_py_123")
        self.assertEqual(client.token, "jwt_py_123")

        orders = client.collection("orders")
        listed = orders.list(q="alex", fields=["customer", "amount"], limit=10)
        self.assertEqual(listed["total"], 1)

        _, url, headers, _ = calls[1]
        self.assertEqual(headers["Authorization"], "Bearer jwt_py_123")
        self.assertEqual(headers["X-Project-Id"], "shop")
        self.assertIn("q=alex", url)
        self.assertIn("fields=customer%2Camount", url)

    def test_public_track_batch_chunking_cms_and_pixel(self) -> None:
        calls = []

        def mock_transport(method, url, headers, body, timeout):
            calls.append((method, url, headers, body))
            parsed = json.loads(body.decode("utf-8")) if body else {}
            if url.endswith("/public/collect"):
                return 201, {}, json.dumps({"ok": True, "id": "ev1"})
            if url.endswith("/public/batch"):
                return 201, {}, json.dumps({"ok": True, "inserted": len(parsed.get("events", []))})
            if "/public/data/posts" in url:
                return 200, {}, json.dumps({"data": [{"id": "p1", "data": {"title": "Hello"}}], "total": 1})
            return 404, {}, "{}"

        client = DynamicApiClient(
            "https://hotrogiaiphapso.info",
            api_key="ak_py_key",
            transport=mock_transport,
        )
        tr = client.track("pageviews", {"path": "/home"})
        self.assertTrue(tr["ok"])
        self.assertEqual(calls[0][2]["X-API-Key"], "ak_py_key")

        events = [{"schema": "clicks", "data": {"i": i}} for i in range(72)]
        batch = client.batch(events)
        self.assertEqual(batch["inserted"], 72)
        self.assertEqual(len(calls), 3)

        cms = client.cms_list("posts", fields=["title"])
        self.assertEqual(cms["data"][0]["data"]["title"], "Hello")

        px = client.pixel_url("pageviews", url="https://demo.test", title="Home")
        self.assertIn("/public/pixel.gif?", px)
        self.assertIn("api_key=ak_py_key", px)

    def test_retry_on_503_and_typed_401_error(self) -> None:
        attempts = 0

        def mock_transport(method, url, headers, body, timeout):
            nonlocal attempts
            attempts += 1
            if url.endswith("/health") and attempts == 1:
                return 503, {}, json.dumps({"error": "Temporary outage"})
            if url.endswith("/health"):
                return 200, {}, json.dumps({"status": "ok"})
            return 401, {}, json.dumps({"error": "Invalid token"})

        client = DynamicApiClient(
            "https://hotrogiaiphapso.info",
            token="expired",
            retries=2,
            retry_delay=0.05,
            transport=mock_transport,
        )
        health = client.health()
        self.assertEqual(health["status"], "ok")
        self.assertEqual(attempts, 2)

        with self.assertRaises(DynamicApiError) as ctx:
            client.me()
        self.assertTrue(ctx.exception.is_unauthorized)
        self.assertEqual(ctx.exception.status_code, 401)


if __name__ == "__main__":
    unittest.main()
