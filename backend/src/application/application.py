from dataclasses import dataclass

from application.ports.payment_gateway import PaymentGateway
from application.ports.storage_health import StorageHealth
from application.usecases.shopping import Shopping


@dataclass(frozen=True)
class Application:
    storage: StorageHealth
    payment_gateway: PaymentGateway
    shopping: Shopping

    def is_ready(self) -> bool:
        return self.storage.is_available()
