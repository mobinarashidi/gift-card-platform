import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from httpx import ASGITransport, AsyncClient

from main import create_app


class ShoppingApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database_path = Path(directory.name) / "gift_cards.sqlite3"
        self.client = self._new_client()
        self.addAsyncCleanup(self.client.aclose)
        credentials = {
            "username": "shopper",
            "password": "a long shopping passphrase",
        }
        registered = await self.client.post("/auth/register", json=credentials)
        self.assertEqual(registered.status_code, 201)
        login = await self.client.post("/auth/login", json=credentials)
        self.assertEqual(login.status_code, 200)
        self.client.headers["Authorization"] = (
            f'Bearer {login.json()["access_token"]}'
        )

    def _new_client(self) -> AsyncClient:
        with patch.dict(os.environ, {"GIFT_CARD_DB_PATH": str(self.database_path)}):
            app = create_app()
        return AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        )

    async def _create_cart(self) -> str:
        response = await self.client.post("/carts")
        self.assertEqual(response.status_code, 201)
        return response.json()["id"]

    async def test_catalog_and_cart_item_changes(self) -> None:
        catalog = await self.client.get("/catalog")
        self.assertEqual(catalog.status_code, 200)
        product_id = catalog.json()[0]["id"]
        cart_id = await self._create_cart()
        item_path = f"/carts/{cart_id}/items/{product_id}"

        await self.client.put(item_path, json={"quantity": 1})
        updated = await self.client.put(item_path, json={"quantity": 3})
        self.assertEqual(updated.json()["items"], [
            {"product_id": product_id, "quantity": 3}
        ])
        self.assertEqual((await self.client.delete(item_path)).json()["items"], [])
        self.assertEqual((await self.client.get(f"/carts/{cart_id}")).json()["items"], [])

    async def test_expired_demo_product_is_visible_but_cannot_be_added(self):
        products = (await self.client.get("/catalog")).json()
        expired = next(item for item in products if item["id"] == "demo-expired-card")
        self.assertTrue(expired["expired"])
        self.assertLess(datetime.fromisoformat(expired["sale_ends_at"]), datetime.now(timezone.utc))
        cart = await self._create_cart()
        response = await self.client.put(
            f"/carts/{cart}/items/{expired['id']}", json={"quantity": 1}
        )
        self.assertEqual(response.status_code, 409)
        self.assertEqual((await self.client.get(f"/carts/{cart}")).json()["items"], [])

    async def test_product_that_expires_in_cart_cannot_be_ordered(self):
        cart = await self._create_cart()
        added = await self.client.put(
            f"/carts/{cart}/items/coffee-card", json={"quantity": 1}
        )
        self.assertEqual(added.status_code, 200)
        self._expire_coffee_product()
        response = await self.client.post(f"/carts/{cart}/orders")
        self.assertEqual(response.status_code, 409)

    async def test_product_that_expires_after_order_cannot_be_paid_for(self):
        cart = await self._create_cart()
        await self.client.put(f"/carts/{cart}/items/coffee-card", json={"quantity": 1})
        order = await self.client.post(f"/carts/{cart}/orders")
        self.assertEqual(order.status_code, 201)
        self._expire_coffee_product()
        path = f'/orders/{order.json()["id"]}/payments'
        self.assertEqual((await self.client.post(f"{path}/wallet")).status_code, 409)
        self.assertEqual((await self.client.post(path)).status_code, 409)
        self.assertEqual((await self.client.get("/wallet")).json()["balance"], 100_000)
        self.assertEqual((await self.client.get(path)).json(), [])

    async def test_deactivated_product_blocks_new_payment(self):
        cart = await self._create_cart()
        await self.client.put(f"/carts/{cart}/items/coffee-card", json={"quantity": 1})
        order = await self.client.post(f"/carts/{cart}/orders")
        self.assertEqual(order.status_code, 201)
        self._change_product(price=50_000, active=False)

        path = f'/orders/{order.json()["id"]}/payments'
        self.assertEqual((await self.client.post(path)).status_code, 409)
        self.assertEqual((await self.client.post(f"{path}/wallet")).status_code, 409)
        self.assertEqual((await self.client.get(path)).json(), [])
        self.assertEqual((await self.client.get("/wallet")).json()["balance"], 100_000)

    def _expire_coffee_product(self) -> None:
        yesterday = datetime.now(timezone.utc) - timedelta(days=1)
        with closing(sqlite3.connect(self.database_path)) as connection, connection:
            connection.execute(
                "UPDATE gift_card_products SET sale_ends_at = ? WHERE id = 'coffee-card'",
                (yesterday.isoformat(),),
            )

    async def test_place_order_rejects_empty_cart(self) -> None:
        cart_id = await self._create_cart()

        response = await self.client.post(f"/carts/{cart_id}/orders")

        self.assertEqual(response.status_code, 409)
        self.assertEqual(response.json(), {
            "detail": "Cannot place an order from an empty cart."
        })

    async def test_placed_order_keeps_prices_after_catalog_change_and_restart(self) -> None:
        cart_id = await self._create_cart()
        await self.client.put(
            f"/carts/{cart_id}/items/coffee-card", json={"quantity": 2}
        )
        self._change_product(price=60_000)

        response = await self.client.post(f"/carts/{cart_id}/orders")

        self.assertEqual(response.status_code, 201)
        order = response.json()
        self.assertEqual(order["status"], "pending_payment")
        self.assertEqual(order["total_amount"], 120_000)
        self.assertEqual(order["items"], [
            {"product_id": "coffee-card", "quantity": 2, "unit_price": 60_000,
             "design_id": "standard", "design_fee": 0}
        ])
        self.assertEqual(
            (await self.client.post(f"/carts/{cart_id}/orders")).status_code, 409
        )

        self._change_product(price=80_000)
        async with self._new_client() as restarted:
            restarted.headers["Authorization"] = self.client.headers["Authorization"]
            catalog = (await restarted.get("/catalog")).json()
            coffee_card = next(item for item in catalog if item["id"] == "coffee-card")
            self.assertEqual(coffee_card["price"], 80_000)
            self.assertEqual(
                (await restarted.get(f'/orders/{order["id"]}')).json(), order
            )

    async def test_checkout_rejects_product_that_became_unavailable(self) -> None:
        cart_id = await self._create_cart()
        await self.client.put(
            f"/carts/{cart_id}/items/coffee-card", json={"quantity": 2}
        )
        self._change_product(price=50_000, active=False)

        response = await self.client.post(f"/carts/{cart_id}/orders")

        self.assertEqual(response.status_code, 409)
        self.assertEqual(
            (await self.client.get(f"/carts/{cart_id}")).json()["items"],
            [{"product_id": "coffee-card", "quantity": 2}],
        )

    async def test_cart_rejects_non_positive_quantity(self) -> None:
        cart_id = await self._create_cart()
        response = await self.client.put(
            f"/carts/{cart_id}/items/coffee-card", json={"quantity": 0}
        )
        self.assertEqual(response.status_code, 422)

    def _change_product(self, *, price: int, active: bool = True) -> None:
        with closing(sqlite3.connect(self.database_path)) as connection, connection:
            connection.execute(
                "UPDATE gift_card_products SET price = ?, active = ? WHERE id = ?",
                (price, active, "coffee-card"),
            )
