from typing import Protocol

from domain.payments.payment_status import PaymentStatus


class GatewayUnavailable(RuntimeError):
    pass


class GatewayMismatch(ValueError):
    pass


class PaymentGateway(Protocol):
    def start_payment(self, attempt_id: str, amount: int) -> str:
        """Start or resume an attempt by ID using an amount in whole tomans."""
        ...

    def get_status(self, reference: str) -> PaymentStatus:
        """Return the current status for a known reference."""
        ...

    def verify_payment(self, reference: str, amount: int) -> PaymentStatus:
        """Check the status and amount using data from the gateway."""
        ...
