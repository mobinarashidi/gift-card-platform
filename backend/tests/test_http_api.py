import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from httpx import ASGITransport, AsyncClient

from main import create_app


class HealthApiTests(unittest.IsolatedAsyncioTestCase):
    async def test_health_returns_ready_with_available_storage(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "gift_cards.sqlite3"
            with patch.dict(os.environ, {"GIFT_CARD_DB_PATH": str(database_path)}):
                app = create_app()

            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                response = await client.get("/health")
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json(), {"status": "ready"})
                self.assertTrue(database_path.is_file())

                schema = (await client.get("/openapi.json")).json()
                self.assertIn("/health", schema["paths"])

    async def test_health_returns_unavailable_if_storage_cannot_be_opened(self):
        with tempfile.TemporaryDirectory() as directory:
            database_path = Path(directory) / "missing" / "gift_cards.sqlite3"
            with patch.dict(os.environ, {"GIFT_CARD_DB_PATH": str(database_path)}):
                app = create_app()

            async with AsyncClient(
                transport=ASGITransport(app=app), base_url="http://test"
            ) as client:
                response = await client.get("/health")

            self.assertEqual(response.status_code, 503)
            self.assertEqual(response.json(), {"status": "unavailable"})
