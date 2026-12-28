import unittest

from fastapi.testclient import TestClient

from service.api import Registration, app


class QueueTests(unittest.TestCase):
    def test_strips_spaces(self):
        self.assertEqual(Registration(alias="  Сова  ", lab=4).alias, "Сова")

    def test_invalid_input(self):
        client = TestClient(app)
        for alias, lab in [("   ", 1), ("А", 4), ("Тест", 0), ("Тест", 21)]:
            response = client.post("/api/tickets", json={"alias": alias, "lab": lab})
            self.assertEqual(response.status_code, 422)

    def test_cannot_set_status_via_form(self):
        data = {"alias": "Кот", "lab": 1, "state": "done"}
        self.assertEqual(TestClient(app).post("/api/tickets", json=data).status_code, 422)
