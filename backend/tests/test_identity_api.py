import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from httpx import ASGITransport, AsyncClient

from adapters.security.passwords import PBKDF2PasswordHasher
from main import create_app


class IdentityApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database_path = Path(directory.name) / "gift_cards.sqlite3"

    def _client(self) -> AsyncClient:
        flags = {"GIFT_CARD_DB_PATH": str(self.database_path)}
        with patch.dict(os.environ, flags):
            app = create_app()
        return AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        )

    async def _account(self, client: AsyncClient, username: str) -> tuple[str, dict]:
        credentials = {"username": username, "password": "a long test passphrase"}
        registered = await client.post("/auth/register", json=credentials)
        self.assertEqual(registered.status_code, 201)
        self.assertEqual(registered.json()["username"], username.lower())
        self.assertNotIn("email", registered.json())
        logged_in = await client.post("/auth/login", json=credentials)
        self.assertEqual(logged_in.status_code, 200)
        token = logged_in.json()["access_token"]
        return registered.json()["id"], {"Authorization": f"Bearer {token}"}

    async def test_register_rejects_duplicate_username_and_wrong_password(self):
        async with self._client() as client:
            await self._account(client, "Owner")
            credentials = {
                "username": "owner",
                "password": "another long passphrase",
            }
            duplicate = await client.post("/auth/register", json=credentials)
            self.assertEqual(duplicate.status_code, 409)
            failed = await client.post("/auth/login", json=credentials)
            self.assertEqual(failed.status_code, 401)

    async def test_register_rejects_invalid_username(self):
        async with self._client() as client:
            response = await client.post(
                "/auth/register",
                json={
                    "username": "owner@example.com",
                    "password": "a long test passphrase",
                },
            )
        self.assertEqual(response.status_code, 422)

    async def test_existing_account_keeps_its_login_identifier(self):
        old_identifier = "owner@example.com"
        password = "a long test passphrase"
        with closing(sqlite3.connect(self.database_path)) as db, db:
            db.execute(
                """CREATE TABLE user_accounts (
                    id TEXT PRIMARY KEY, email TEXT NOT NULL UNIQUE,
                    password_hash TEXT NOT NULL
                )"""
            )
            db.execute(
                "INSERT INTO user_accounts VALUES (?, ?, ?)",
                ("legacy-owner", old_identifier,
                 PBKDF2PasswordHasher().hash_password(password)),
            )

        async with self._client() as client:
            response = await client.post(
                "/auth/login",
                json={"username": old_identifier, "password": password},
            )
            self.assertEqual(response.status_code, 200)
            headers = {"Authorization": f'Bearer {response.json()["access_token"]}'}
            cart = await client.post("/carts", headers=headers)
            self.assertEqual(cart.status_code, 201)
            self.assertEqual(cart.json()["owner_id"], "legacy-owner")
            await self._account(client, "new_owner")

    async def test_protected_routes_require_unexpired_token(self):
        async with self._client() as client:
            self.assertEqual((await client.get("/catalog")).status_code, 200)
            anonymous = await client.post("/carts")
            self.assertEqual(anonymous.status_code, 401)
            self.assertEqual(anonymous.headers["WWW-Authenticate"], "Bearer")
            self.assertEqual((await client.get("/loyalty/me")).status_code, 401)

            _, headers = await self._account(client, "owner")
            with closing(sqlite3.connect(self.database_path)) as db, db:
                db.execute("UPDATE user_sessions SET expires_at = 0")
            expired = await client.post("/carts", headers=headers)
            self.assertEqual(expired.status_code, 401)

    async def test_second_user_cannot_access_first_users_cart_or_order(self):
        async with self._client() as client:
            _, first = await self._account(client, "first")
            _, second = await self._account(client, "second")
            cart = (await client.post("/carts", headers=first)).json()
            path = f'/carts/{cart["id"]}'
            item = f"{path}/items/coffee-card"

            added = await client.put(item, json={"quantity": 1}, headers=first)
            self.assertEqual(added.status_code, 200)
            for method, endpoint, body in (
                ("GET", path, None),
                ("PUT", item, {"quantity": 2}),
                ("DELETE", item, None),
                ("POST", f"{path}/orders", None),
            ):
                with self.subTest(method=method):
                    response = await client.request(
                        method, endpoint, headers=second, json=body
                    )
                    self.assertEqual(response.status_code, 404)

            order = await client.post(f"{path}/orders", headers=first)
            self.assertEqual(order.status_code, 201)
            self.assertEqual(order.json()["items"][0]["quantity"], 1)
            order_path = f'/orders/{order.json()["id"]}'
            owner = await client.get(order_path, headers=first)
            other = await client.get(order_path, headers=second)
            self.assertEqual(owner.status_code, 200)
            self.assertEqual(other.status_code, 404)

    async def test_loyalty_returns_only_current_users_balance(self):
        async with self._client() as client:
            owner_id, first = await self._account(client, "owner")
            _, second = await self._account(client, "other")
            with closing(sqlite3.connect(self.database_path)) as db, db:
                db.execute(
                    "INSERT INTO loyalty_accounts VALUES (?, ?)", (owner_id, 12)
                )

            owner = await client.get("/loyalty/me", headers=first)
            other = await client.get(
                "/loyalty/me", headers=second, params={"user_id": owner_id}
            )
            self.assertEqual(owner.json(), {"available_points": 12})
            self.assertEqual(other.json(), {"available_points": 0})

    async def test_existing_anonymous_cart_remains_unowned(self):
        with closing(sqlite3.connect(self.database_path)) as db, db:
            db.execute("CREATE TABLE carts (id TEXT PRIMARY KEY)")
            db.execute("INSERT INTO carts VALUES (?)", ("legacy-cart",))

        async with self._client() as client:
            _, headers = await self._account(client, "owner")
            legacy = await client.get("/carts/legacy-cart", headers=headers)
            self.assertEqual(legacy.status_code, 404)
            self.assertEqual(
                (await client.post("/carts", headers=headers)).status_code, 201
            )
        with closing(sqlite3.connect(self.database_path)) as db:
            existing = db.execute(
                "SELECT owner_id FROM carts WHERE id = 'legacy-cart'"
            ).fetchone()
        self.assertEqual(existing, (None,))
