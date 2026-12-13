from dataclasses import dataclass

from application.ports.payment_gateway import PaymentGateway
from application.ports.storage_health import StorageHealth


@dataclass(frozen=True)
class Application:
    storage: StorageHealth
    payment_gateway: PaymentGateway

    def is_ready(self) -> bool:
        return self.storage.is_available()
