import argparse
import os
from pathlib import Path
from typing import TYPE_CHECKING

from adapters.payments.simulated_payment_gateway import (
    SimulatedPaymentGateway,
)
from adapters.persistence.sqlite_identity_store import SQLiteIdentityStore
from adapters.persistence.sqlite_loyalty_store import SQLiteLoyaltyStore
from adapters.persistence.sqlite_shopping_store import SQLiteShoppingStore
from adapters.persistence.sqlite_storage import SQLiteStorage
from adapters.security.passwords import PBKDF2PasswordHasher
from application.application import Application
from application.usecases.identity import Identity
from application.usecases.payments import Payments
from application.usecases.shopping import Shopping
from application.usecases.wallet import Wallet
from domain.payments.payment_status import PaymentStatus

if TYPE_CHECKING:
    from fastapi import FastAPI


def build_application(
    database_path: Path, *, payment_status: PaymentStatus = PaymentStatus.PENDING
) -> Application:
    storage = SQLiteStorage(database_path)
    identity_store = SQLiteIdentityStore(database_path)
    loyalty_store = SQLiteLoyaltyStore(database_path)
    shopping_store = SQLiteShoppingStore(database_path)
    if storage.is_available():
        identity_store.initialize()
        shopping_store.initialize()
        loyalty_store.initialize()
    gateway = SimulatedPaymentGateway(payment_status)
    return Application(
        storage=storage,
        payment_gateway=gateway,
        shopping=Shopping(shopping_store),
        payments=Payments(shopping_store, gateway),
        identity=Identity(identity_store, PBKDF2PasswordHasher()),
        loyalty_store=loyalty_store,
        wallet=Wallet(shopping_store),
    )


def create_app() -> "FastAPI":
    from adapters.http.api import create_http_app

    database_path = Path(os.environ.get("GIFT_CARD_DB_PATH", "gift_cards.sqlite3"))
    payment_status = PaymentStatus(
        os.getenv("GIFT_CARD_PAYMENT_RESULT", "succeeded")
    )
    return create_http_app(
        build_application(database_path, payment_status=payment_status)
    )


def main() -> int:
    parser = argparse.ArgumentParser(description="Check gift card platform readiness.")
    parser.add_argument(
        "--database",
        type=Path,
        default=Path("gift_cards.sqlite3"),
        help="Path to the SQLite database.",
    )
    args = parser.parse_args()
    if build_application(args.database).is_ready():
        print("Gift card platform is ready.")
        return 0
    print("Gift card platform is not ready. SQLite is unavailable.")
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
