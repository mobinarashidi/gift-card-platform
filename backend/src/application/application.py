from dataclasses import dataclass

from application.ports.loyalty_store import LoyaltyStore
from application.ports.payment_gateway import PaymentGateway
from application.ports.storage_health import StorageHealth
from application.usecases.identity import Identity
from application.usecases.payments import Payments
from application.usecases.shopping import Shopping
from application.usecases.wallet import Wallet


@dataclass(frozen=True)
class Application:
    storage: StorageHealth
    payment_gateway: PaymentGateway
    shopping: Shopping
    payments: Payments
    identity: Identity
    loyalty_store: LoyaltyStore
    wallet: Wallet

    def is_ready(self) -> bool:
        return self.storage.is_available()

    def available_points(self, user_id: str) -> int:
        return self.loyalty_store.get_account(user_id).available_points
