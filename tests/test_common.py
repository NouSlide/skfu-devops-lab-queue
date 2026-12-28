"""Автономные тесты HTTP-контракта. Запускать без экземпляра PostgreSQL."""
import unittest
from unittest.mock import patch

import psycopg
from fastapi.testclient import TestClient

from service.api import app

client = TestClient(app)


class PlatformTests(unittest.TestCase):
    def test_ui_served(self):
        self.assertIn("text/html", client.get("/").headers["content-type"])
        for url in ("/static/site.css", "/static/common.js", "/static/app.js"):
            self.assertEqual(client.get(url).status_code, 200)

    def test_health_does_not_need_database(self):
        with patch("service.db.database", side_effect=AssertionError):
            data = client.get("/health").json()
            self.assertEqual(data["status"], "ok")
            self.assertIn("version", data)

    def test_readiness_failure_is_visible(self):
        with patch("service.db.database", side_effect=psycopg.OperationalError("private")):
            reply = client.get("/ready")
            self.assertEqual(reply.status_code, 503)
            self.assertNotIn("private", reply.text)
            metrics = client.get("/metrics").text
            self.assertIn("app_db_up 0.0", metrics)
            self.assertIn("app_http_requests_total", metrics)
