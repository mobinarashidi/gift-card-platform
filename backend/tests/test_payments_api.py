import asyncio
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from pathlib import Path
from unittest.mock import patch

from httpx import ASGITransport, AsyncClient

from adapters.payments.simulated_payment_gateway import SimulatedPaymentGateway
from application.ports.payment_gateway import GatewayUnavailable
from main import create_app


class PaymentsApiTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self) -> None:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.database_path = Path(directory.name) / "gift_cards.sqlite3"
        self.client = self._client("succeeded")
        self.addAsyncCleanup(self.client.aclose)
        self.headers = await self._register_and_login("buyer")

    def _client(self, result: str, headers=None) -> AsyncClient:
        flags = {
            "GIFT_CARD_DB_PATH": str(self.database_path),
            "GIFT_CARD_PAYMENT_RESULT": result,
        }
        with patch.dict(os.environ, flags):
            app = create_app()
        return AsyncClient(
            transport=ASGITransport(app=app),
            base_url="http://test",
            headers=headers,
        )

    async def _register_and_login(self, username: str) -> dict[str, str]:
        credentials = {
            "username": username,
            "password": "a temporary payments passphrase",
        }
        response = await self.client.post("/auth/register", json=credentials)
        self.assertEqual(response.status_code, 201)
        login = await self.client.post("/auth/login", json=credentials)
        self.assertEqual(login.status_code, 200)
        return {"Authorization": f'Bearer {login.json()["access_token"]}'}

    async def _filled_cart(self) -> str:
        cart = await self.client.post("/carts", headers=self.headers)
        self.assertEqual(cart.status_code, 201)
        cart_path = f'/carts/{cart.json()["id"]}'
        for product, quantity in (("coffee-card", 2), ("bookshop-card", 1)):
            item = await self.client.put(
                f"{cart_path}/items/{product}", json={"quantity": quantity},
                headers=self.headers,
            )
            self.assertEqual(item.status_code, 200)
        return cart_path

    async def _order(self, points: int = 0) -> dict:
        cart_path = await self._filled_cart()
        order = await self.client.post(
            f"{cart_path}/orders", headers=self.headers,
            json={"points_to_redeem": points},
        )
        self.assertEqual(order.status_code, 201)
        return order.json()

    async def _start(self, client: AsyncClient, order_id: str) -> dict:
        response = await client.post(f"/orders/{order_id}/payments")
        self.assertEqual(response.status_code, 201)
        return response.json()

    async def _points(self, client: AsyncClient) -> int:
        response = await client.get("/loyalty/me")
        self.assertEqual(response.status_code, 200)
        return response.json()["available_points"]

    async def _earn_twenty_points(self, client: AsyncClient) -> None:
        order = await self._order()
        attempt = await self._start(client, order["id"])
        response = await client.post(
            f'/orders/{order["id"]}/payments/{attempt["id"]}/verify'
        )
        self.assertEqual(response.json()["status"], "succeeded")
        self.assertEqual(await self._points(client), 20)

    async def test_success_issues_one_card_per_unit_and_verification_is_idempotent(self):
        order = await self._order()
        order_path = f'/orders/{order["id"]}'

        async with self._client("succeeded", self.headers) as client:
            attempt = await self._start(client, order["id"])
            self.assertEqual(attempt["amount"], order["total_amount"])
            self.assertEqual(attempt["status"], "pending")
            self.assertEqual((await client.get(order_path)).json()["cards"], [])
            verify = f'{order_path}/payments/{attempt["id"]}/verify'
            responses = await asyncio.gather(client.post(verify), client.post(verify))
            for response in responses:
                self.assertEqual(response.status_code, 200)
                self.assertEqual(response.json()["status"], "succeeded")

            details = (await client.get(order_path)).json()
            self.assertEqual(details["status"], "paid")
            self.assertEqual(await self._points(client), 20)
            self.assertEqual(
                [(card["product_id"], card["unit_number"])
                 for card in details["cards"]],
                [("bookshop-card", 1), ("coffee-card", 1), ("coffee-card", 2)],
            )
            self.assertEqual(len({card["code"] for card in details["cards"]}), 3)
            self.assertTrue(all(card["status"] == "active" for card in details["cards"]))
            self.assertEqual((await client.post(f"{order_path}/payments")).status_code, 409)

        async with self._client("failed", self.headers) as restarted:
            replay = await restarted.post(verify)
            self.assertEqual(replay.json()["status"], "succeeded")
            self.assertEqual((await restarted.get(order_path)).json(), details)

    async def test_failed_attempt_leaves_order_unpaid_and_allows_retry(self):
        order = await self._order()
        path = f'/orders/{order["id"]}'
        async with self._client("failed", self.headers) as client:
            attempt = await self._start(client, order["id"])
            response = await client.post(f'{path}/payments/{attempt["id"]}/verify')
            self.assertEqual(response.json()["status"], "failed")
            details = (await client.get(path)).json()
            self.assertEqual(details["status"], "pending_payment")
            self.assertEqual(details["cards"], [])

        async with self._client("succeeded", self.headers) as client:
            retry = await self._start(client, order["id"])
            self.assertNotEqual(retry["id"], attempt["id"])
            response = await client.post(f'{path}/payments/{retry["id"]}/verify')
            self.assertEqual(response.json()["status"], "succeeded")
            history = (await client.get(f"{path}/payments")).json()
            self.assertEqual([attempt["status"] for attempt in history], [
                "failed", "succeeded",
            ])

    async def test_unknown_result_blocks_new_attempt_and_can_resume_after_restart(self):
        order = await self._order()
        path = f'/orders/{order["id"]}'
        async with self._client("pending", self.headers) as client:
            attempt = await self._start(client, order["id"])
            verify = f'{path}/payments/{attempt["id"]}/verify'
            self.assertEqual((await client.post(verify)).json()["status"], "pending")
            self.assertEqual((await client.post(f"{path}/payments")).status_code, 409)
            details = (await client.get(path)).json()
            self.assertEqual(details["status"], "pending_payment")
            self.assertEqual(details["cards"], [])

        async with self._client("succeeded", self.headers) as restarted:
            outcome = (await restarted.post(verify)).json()
            self.assertEqual(outcome["status"], "succeeded")
            self.assertEqual(outcome["gateway_reference"], attempt["gateway_reference"])

    async def test_interrupted_gateway_start_can_be_resumed(self):
        order = await self._order()
        path = f'/orders/{order["id"]}'
        async with self._client("succeeded", self.headers) as client:
            with patch.object(
                SimulatedPaymentGateway, "start_payment", side_effect=GatewayUnavailable
            ):
                attempt = await self._start(client, order["id"])
            self.assertIsNone(attempt["gateway_reference"])
            self.assertEqual(attempt["status"], "pending")
            verify = f'{path}/payments/{attempt["id"]}/verify'
            outcome = (await client.post(verify)).json()
            self.assertEqual(outcome["status"], "succeeded")

    async def test_card_storage_failure_rolls_back_order_and_confirmation(self):
        order = await self._order()
        path = f'/orders/{order["id"]}'
        async with self._client("succeeded", self.headers) as client:
            attempt = await self._start(client, order["id"])
            verify = f'{path}/payments/{attempt["id"]}/verify'
            with closing(sqlite3.connect(self.database_path)) as db, db:
                db.execute(
                    """CREATE TRIGGER fail_card_insert BEFORE INSERT ON issued_gift_cards
                       BEGIN SELECT RAISE(ABORT, 'card unavailable'); END"""
                )

            self.assertEqual((await client.post(verify)).status_code, 503)
            details = (await client.get(path)).json()
            self.assertEqual(details["status"], "pending_payment")
            self.assertEqual(details["cards"], [])
            self.assertEqual((await client.get(f"{path}/payments")).json(), [attempt])
            self.assertEqual(await self._points(client), 0)

            with closing(sqlite3.connect(self.database_path)) as db, db:
                db.execute("DROP TRIGGER fail_card_insert")
            self.assertEqual((await client.post(verify)).json()["status"], "succeeded")
            self.assertEqual(len((await client.get(path)).json()["cards"]), 3)
            self.assertEqual(await self._points(client), 20)

    async def test_another_user_cannot_access_payment_or_issued_cards(self):
        order = await self._order()
        path = f'/orders/{order["id"]}'
        async with self._client("succeeded", self.headers) as owner:
            attempt = await self._start(owner, order["id"])
            verify = f'{path}/payments/{attempt["id"]}/verify'
            self.assertEqual((await owner.post(verify)).json()["status"], "succeeded")

        other_headers = await self._register_and_login("other_buyer")
        async with self._client("succeeded", other_headers) as other:
            self.assertEqual((await other.get(path)).status_code, 404)
            self.assertEqual((await other.get(f"{path}/payments")).status_code, 404)
            self.assertEqual((await other.post(f"{path}/payments")).status_code, 404)
            self.assertEqual((await other.post(verify)).status_code, 404)

    async def test_discount_is_reserved_then_consumed_and_earnings_use_net_amount(self):
        async with self._client("succeeded", self.headers) as client:
            await self._earn_twenty_points(client)
            order = await self._order(points=3)
            self.assertEqual(order["points_to_redeem"], 3)
            self.assertEqual(order["discount_amount"], 3_000)
            self.assertEqual(order["subtotal_amount"], 200_000)
            self.assertEqual(order["total_amount"], 197_000)
            self.assertEqual(await self._points(client), 20)

            attempt = await self._start(client, order["id"])
            self.assertEqual(attempt["amount"], 197_000)
            self.assertEqual(await self._points(client), 17)
            verify = f'/orders/{order["id"]}/payments/{attempt["id"]}/verify'
            for _ in range(2):
                result = await client.post(verify)
                self.assertEqual(result.json()["status"], "succeeded")
            self.assertEqual(await self._points(client), 36)

    async def test_failed_confirmation_write_preserves_the_loyalty_reservation(self):
        async with self._client("succeeded", self.headers) as client:
            await self._earn_twenty_points(client)
            order = await self._order(points=3)
            attempt = await self._start(client, order["id"])
            path = f'/orders/{order["id"]}'
            verify = f'{path}/payments/{attempt["id"]}/verify'
            with closing(sqlite3.connect(self.database_path)) as db, db:
                db.execute(
                    """CREATE TRIGGER reject_confirmation
                       BEFORE UPDATE OF status ON payment_attempts
                       WHEN NEW.status = 'succeeded'
                       BEGIN SELECT RAISE(ABORT, 'confirmation unavailable'); END"""
                )

            self.assertEqual((await client.post(verify)).status_code, 503)
            self.assertEqual(await self._points(client), 17)
            details = (await client.get(path)).json()
            self.assertEqual(details["status"], "pending_payment")
            self.assertEqual(details["cards"], [])
            self.assertEqual(
                (await client.get(f"{path}/payments")).json(), [attempt]
            )

            with closing(sqlite3.connect(self.database_path)) as db, db:
                db.execute("DROP TRIGGER reject_confirmation")
            self.assertEqual(
                (await client.post(verify)).json()["status"], "succeeded"
            )
            self.assertEqual(await self._points(client), 36)

    async def test_pending_keeps_reservation_and_definitive_failure_releases_it_once(self):
        async with self._client("succeeded", self.headers) as client:
            await self._earn_twenty_points(client)

        order = await self._order(points=3)
        async with self._client("pending", self.headers) as client:
            attempt = await self._start(client, order["id"])
            verify = f'/orders/{order["id"]}/payments/{attempt["id"]}/verify'
            self.assertEqual((await client.post(verify)).json()["status"], "pending")
            self.assertEqual(await self._points(client), 17)

        async with self._client("failed", self.headers) as client:
            self.assertEqual(await self._points(client), 17)
            for _ in range(2):
                self.assertEqual((await client.post(verify)).json()["status"], "failed")
            self.assertEqual(await self._points(client), 20)

        async with self._client("pending", self.headers) as client:
            retry = await self._start(client, order["id"])
            self.assertNotEqual(retry["id"], attempt["id"])
            self.assertEqual(await self._points(client), 17)

    async def test_checkout_rejects_insufficient_points_and_keeps_cart(self):
        path = await self._filled_cart()
        async with self._client("succeeded", self.headers) as client:
            response = await client.post(
                f"{path}/orders", json={"points_to_redeem": 1}
            )
            self.assertEqual(response.status_code, 409)
            self.assertIn("Not enough", response.json()["detail"])
            self.assertEqual(len((await client.get(path)).json()["items"]), 2)

    async def test_concurrent_payments_cannot_reserve_the_same_points(self):
        async with self._client("succeeded", self.headers) as client:
            await self._earn_twenty_points(client)
            first = await self._order(points=15)
            second = await self._order(points=15)
            responses = await asyncio.gather(
                client.post(f'/orders/{first["id"]}/payments'),
                client.post(f'/orders/{second["id"]}/payments'),
            )
            self.assertEqual(sorted(r.status_code for r in responses), [201, 409])
            self.assertEqual(await self._points(client), 5)
