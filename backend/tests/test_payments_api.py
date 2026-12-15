import asyncio
import os
import sqlite3
import tempfile
import unittest
from contextlib import closing
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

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

    async def _order(self, use_loyalty: bool = False) -> dict:
        cart_path = await self._filled_cart()
        order = await self.client.post(
            f"{cart_path}/orders", headers=self.headers,
            json={"use_loyalty": use_loyalty},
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

    async def test_order_history_returns_only_owned_summaries_newest_first(self):
        older = await self._order()
        newer = await self._order()
        other_headers = await self._register_and_login("history_other")
        self.assertEqual((await self.client.get("/orders")).status_code, 401)

        async with self._client("succeeded", self.headers) as owner:
            attempt = await self._start(owner, older["id"])
            await owner.post(f'/orders/{older["id"]}/payments/{attempt["id"]}/verify')
            response = await owner.get("/orders")
            self.assertEqual(response.status_code, 200)
            self.assertEqual(response.json(), [
                {"id": newer["id"], "status": "pending_payment",
                 "total_amount": 200_000, "card_count": 3},
                {"id": older["id"], "status": "paid",
                 "total_amount": 200_000, "card_count": 3},
            ])
            details = await owner.get(f'/orders/{older["id"]}')
            self.assertEqual(len(details.json()["cards"]), 3)

        async with self._client("succeeded", other_headers) as other:
            self.assertEqual((await other.get("/orders")).json(), [])
            self.assertEqual((await other.get(f'/orders/{older["id"]}')).status_code, 404)

    async def test_removed_design_options_preserve_existing_order_totals(self):
        async with self._client("succeeded", self.headers) as client:
            self.assertEqual((await client.get("/catalog/designs")).status_code, 404)
            cart = (await client.post("/carts")).json()
            path = f'/carts/{cart["id"]}'
            item = f"{path}/items/coffee-card"
            await client.put(item, json={"quantity": 1})
            self.assertEqual(
                (await client.put(f"{item}/design", json={"design_id": "botanical"})).status_code, 404
            )
            quote = (await client.get(f"{path}/quote")).json()
            self.assertEqual(quote["total_amount"], 50_000)
            order = (await client.post(f"{path}/orders")).json()
            self.assertEqual(order["design_fee_total"], 0)

        # An order placed before the change keeps its saved design and price.
        with closing(sqlite3.connect(self.database_path)) as db, db:
            db.execute(
                "UPDATE order_lines SET design_id = 'botanical', design_fee = 20_000 WHERE order_id = ?",
                (order["id"],),
            )
            db.execute("UPDATE orders SET total_amount = 70_000 WHERE id = ?", (order["id"],))

        async with self._client("succeeded", self.headers) as restarted:
            saved = (await restarted.get(f'/orders/{order["id"]}')).json()
            self.assertEqual(saved["total_amount"], 70_000)
            self.assertEqual(saved["discount_amount"], 0)
            payment = await restarted.post(f'/orders/{order["id"]}/payments/wallet')
            self.assertEqual(payment.json()["status"], "succeeded")
            self.assertEqual(await self._points(restarted), 7)
            cards = (await restarted.get("/cards/me")).json()
            self.assertEqual(cards[0]["card"]["design_id"], "botanical")
            self.assertEqual(cards[0]["card"]["unit_price"], 50_000)

    async def test_gift_note_fee_does_not_increase_points_and_cards_are_private(self):
        async with self._client("succeeded", self.headers) as client:
            for gift_note in (None, "  Enjoy a coffee!  "):
                cart = await client.post("/carts")
                cart_path = f'/carts/{cart.json()["id"]}'
                await client.put(
                    f"{cart_path}/items/coffee-card", json={"quantity": 1}
                )
                if gift_note:
                    invalid = await client.post(f"{cart_path}/orders", json={"gift_note": " "})
                    self.assertEqual(invalid.status_code, 422)
                    invalid_name = await client.post(
                        f"{cart_path}/orders", json={"gift_recipient": "x" * 81}
                    )
                    self.assertEqual(invalid_name.status_code, 422)
                order = await client.post(f"{cart_path}/orders", json={
                    "use_loyalty": gift_note is not None, "gift_note": gift_note,
                    "gift_recipient": "  سارا  " if gift_note else None,
                })
                self.assertEqual(order.status_code, 201)
                result = order.json()
                self.assertEqual(result["subtotal_amount"], 50_000)
                self.assertEqual(result["discount_amount"], 5_000 if gift_note else 0)
                self.assertEqual(result["gift_note_fee"], 5_000 if gift_note else 0)
                self.assertEqual(result["total_amount"], 50_000)
                payment = await client.post(f'/orders/{result["id"]}/payments/wallet')
                self.assertEqual(payment.json()["status"], "succeeded")

            self.assertEqual(await self._points(client), 4)
            self.assertEqual((await client.get("/wallet")).json()["balance"], 0)
            response = await client.get("/cards/me")
            self.assertEqual(response.status_code, 200)
            cards = response.json()
            self.assertEqual(len(cards), 2)
            gifted = next(item for item in cards if item["card"]["gift_note"])
            self.assertEqual(gifted["title"], "Coffee Gift Card")
            self.assertEqual(gifted["order_id"], result["id"])
            self.assertEqual(gifted["card"]["unit_price"], 50_000)
            self.assertEqual(gifted["card"]["gift_note"], "Enjoy a coffee!")
            self.assertEqual(gifted["card"]["gift_recipient"], "سارا")
            self.assertEqual(result["gift_recipient"], "سارا")
            self.assertTrue(any(item["card"]["gift_recipient"] is None for item in cards))
            self.assertEqual(gifted["card"]["status"], "active")

        other = await self._register_and_login("no_cards")
        self.assertEqual((await self.client.get("/cards/me", headers=other)).json(), [])
        self.assertEqual((await self.client.get("/cards/me")).status_code, 401)

    async def test_wallet_failure_then_discounted_retry_debits_only_once(self):
        async with self._client("succeeded", self.headers) as client:
            await self._earn_twenty_points(client)
            order = await self._order(use_loyalty=True)
            path = f'/orders/{order["id"]}'

            failed = await client.post(f"{path}/payments/wallet")
            self.assertEqual(failed.status_code, 200)
            self.assertEqual(failed.json()["status"], "failed")
            self.assertEqual((await client.get("/wallet")).json()["balance"], 100_000)
            self.assertEqual(await self._points(client), 20)
            self.assertEqual((await client.get(path)).json()["cards"], [])

            top_up = f"/wallet/demo-top-ups/{uuid4()}"
            first = await client.put(top_up)
            replayed_top_up = await client.put(top_up)
            self.assertEqual(first.json()["balance"], 200_000)
            self.assertEqual(replayed_top_up.json(), first.json())

            results = await asyncio.gather(
                client.post(f"{path}/payments/wallet"),
                client.post(f"{path}/payments/wallet"),
            )
            self.assertTrue(all(result.status_code == 200 for result in results))
            self.assertEqual(results[0].json(), results[1].json())
            self.assertEqual(results[0].json()["status"], "succeeded")
            self.assertEqual(results[0].json()["amount"], 180_000)
            self.assertEqual(await self._points(client), 18)
            details = (await client.get(path)).json()
            self.assertEqual(details["status"], "paid")
            self.assertEqual(len(details["cards"]), 3)
            history = (await client.get(f"{path}/payments")).json()
            self.assertEqual([attempt["status"] for attempt in history], [
                "failed", "succeeded",
            ])

        async with self._client("failed", self.headers) as restarted:
            self.assertEqual((await restarted.get("/wallet")).json()["balance"], 20_000)
            self.assertEqual((await restarted.get(path)).json(), details)

    async def test_welcome_credit_is_granted_only_on_registration(self):
        async with self._client("succeeded", self.headers) as client:
            self.assertEqual((await client.get("/wallet")).json()["balance"], 100_000)
            login_data = {
                "username": "buyer",
                "password": "a temporary payments passphrase",
            }
            duplicate = await client.post("/auth/register", json=login_data)
            self.assertEqual(duplicate.status_code, 409)
            top_up = await client.put(f"/wallet/demo-top-ups/{uuid4()}")
            self.assertEqual(top_up.json()["balance"], 200_000)

        async with self._client("succeeded") as restarted:
            login = await restarted.post("/auth/login", json=login_data)
            self.assertEqual(login.status_code, 200)
            restarted.headers["Authorization"] = f'Bearer {login.json()["access_token"]}'
            self.assertEqual((await restarted.get("/wallet")).json()["balance"], 200_000)

    async def test_wallet_is_private_and_existing_gateway_attempt_blocks_charge(self):
        order = await self._order()
        path = f'/orders/{order["id"]}/payments'
        self.assertEqual((await self.client.get("/wallet")).status_code, 401)
        other = await self._register_and_login("other_buyer")
        self.assertEqual(
            (await self.client.post(f"{path}/wallet", headers=other)).status_code, 404
        )

        async with self._client("pending", self.headers) as client:
            await self._start(client, order["id"])
            self.assertEqual((await client.post(f"{path}/wallet")).status_code, 409)
            self.assertEqual(len((await client.get(path)).json()), 1)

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

    async def test_issued_card_expires_at_its_deadline_and_payment_replay_cannot_reactivate_it(self):
        order = await self._order()
        order_path = f'/orders/{order["id"]}'

        async with self._client("succeeded", self.headers) as client:
            attempt = await self._start(client, order["id"])
            verify = f'{order_path}/payments/{attempt["id"]}/verify'
            issued_at = datetime.now(timezone.utc)
            with patch("application.usecases.payments.datetime") as payment_clock:
                payment_clock.now.return_value = issued_at
                self.assertEqual((await client.post(verify)).json()["status"], "succeeded")

            deadline = issued_at + timedelta(days=365)
            for now, expected in (
                (deadline - timedelta(seconds=1), "active"),
                (deadline, "expired"),
            ):
                with (
                    patch("application.order_details.datetime") as details_clock,
                    patch("application.usecases.shopping.datetime") as cards_clock,
                ):
                    details_clock.now.return_value = now
                    cards_clock.now.return_value = now
                    before = (await client.get(order_path)).json()["cards"]
                    self.assertEqual(len(before), 3)
                    self.assertTrue(all(card["status"] == expected for card in before))
                    self.assertTrue(all(datetime.fromisoformat(card["expires_at"]) == deadline for card in before))

                    self.assertEqual((await client.post(verify)).json()["status"], "succeeded")
                    self.assertEqual((await client.get(order_path)).json()["cards"], before)
                    purchased = (await client.get("/cards/me")).json()
                    self.assertCountEqual([item["card"] for item in purchased], before)
                    self.assertEqual(await self._points(client), 20)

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
            order = await self._order(use_loyalty=True)
            self.assertEqual(order["points_to_redeem"], 20)
            self.assertEqual(order["discount_amount"], 20_000)
            self.assertEqual(order["subtotal_amount"], 200_000)
            self.assertEqual(order["total_amount"], 180_000)
            self.assertEqual(await self._points(client), 20)

            attempt = await self._start(client, order["id"])
            self.assertEqual(attempt["amount"], 180_000)
            self.assertEqual(await self._points(client), 0)
            verify = f'/orders/{order["id"]}/payments/{attempt["id"]}/verify'
            for _ in range(2):
                result = await client.post(verify)
                self.assertEqual(result.json()["status"], "succeeded")
            self.assertEqual(await self._points(client), 18)

    async def test_failed_confirmation_write_preserves_the_loyalty_reservation(self):
        async with self._client("succeeded", self.headers) as client:
            await self._earn_twenty_points(client)
            order = await self._order(use_loyalty=True)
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
            self.assertEqual(await self._points(client), 0)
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
            self.assertEqual(await self._points(client), 18)

    async def test_pending_keeps_reservation_and_definitive_failure_releases_it_once(self):
        async with self._client("succeeded", self.headers) as client:
            await self._earn_twenty_points(client)

        order = await self._order(use_loyalty=True)
        async with self._client("pending", self.headers) as client:
            attempt = await self._start(client, order["id"])
            verify = f'/orders/{order["id"]}/payments/{attempt["id"]}/verify'
            self.assertEqual((await client.post(verify)).json()["status"], "pending")
            self.assertEqual(await self._points(client), 0)

        async with self._client("failed", self.headers) as client:
            self.assertEqual(await self._points(client), 0)
            for _ in range(2):
                self.assertEqual((await client.post(verify)).json()["status"], "failed")
            self.assertEqual(await self._points(client), 20)

        async with self._client("pending", self.headers) as client:
            retry = await self._start(client, order["id"])
            self.assertNotEqual(retry["id"], attempt["id"])
            self.assertEqual(await self._points(client), 0)

    async def test_checkout_rejects_manually_entered_points_and_uses_zero_if_unavailable(self):
        path = await self._filled_cart()
        async with self._client("succeeded", self.headers) as client:
            response = await client.post(
                f"{path}/orders", json={"points_to_redeem": 1}
            )
            self.assertEqual(response.status_code, 422)
            self.assertEqual(len((await client.get(path)).json()["items"]), 2)
            quote = (await client.get(f"{path}/quote")).json()
            self.assertEqual(quote["points_to_redeem"], 0)
            order = await client.post(f"{path}/orders", json={"use_loyalty": True})
            self.assertEqual(order.status_code, 201)
            self.assertEqual(order.json()["discount_amount"], 0)

    async def test_discount_quote_enforces_percentage_floor_and_whole_points(self):
        async with self._client("succeeded", self.headers) as client:
            await self._earn_twenty_points(client)
            for price, selected_points, use_loyalty in (
                (30_000, 15, True),
                (12_999, 2, True),
                (9_000, 0, True),
                (30_000, 15, False),
            ):
                with self.subTest(price=price, use_loyalty=use_loyalty):
                    with closing(sqlite3.connect(self.database_path)) as db, db:
                        db.execute(
                            "UPDATE gift_card_products SET price = ? WHERE id = 'coffee-card'",
                            (price,),
                        )
                    cart = await client.post("/carts")
                    path = f'/carts/{cart.json()["id"]}'
                    item = await client.put(
                        f"{path}/items/coffee-card", json={"quantity": 1}
                    )
                    self.assertEqual(item.status_code, 200)
                    quote = await client.get(f"{path}/quote")
                    self.assertEqual(quote.status_code, 200)
                    self.assertEqual(quote.json(), {
                        "subtotal_amount": price, "points_to_redeem": selected_points,
                        "discount_amount": selected_points * 1_000,
                        "total_amount": price - selected_points * 1_000,
                        "gift_note_option_fee": 5_000, "max_gift_note_length": 180,
                        "max_gift_recipient_length": 80,
                    })
                    response = await client.post(
                        f"{path}/orders", json={"use_loyalty": use_loyalty}
                    )
                    self.assertEqual(response.status_code, 201)
                    discount = selected_points * 1_000 if use_loyalty else 0
                    self.assertEqual(response.json()["total_amount"], price - discount)
                    self.assertEqual(await self._points(client), 20)

    async def test_concurrent_payments_cannot_reserve_the_same_points(self):
        async with self._client("succeeded", self.headers) as client:
            await self._earn_twenty_points(client)
            first = await self._order(use_loyalty=True)
            second = await self._order(use_loyalty=True)
            responses = await asyncio.gather(
                client.post(f'/orders/{first["id"]}/payments'),
                client.post(f'/orders/{second["id"]}/payments'),
            )
            self.assertEqual(sorted(r.status_code for r in responses), [201, 409])
            self.assertEqual(await self._points(client), 0)
