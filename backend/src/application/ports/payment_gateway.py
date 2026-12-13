from typing import Protocol

from domain.payments.payment_status import PaymentStatus


class PaymentGateway(Protocol):
    def start_payment(self, attempt_id: str, amount: int) -> str:
        """Return the gateway reference for an attempt in whole tomans."""
        ...

    def get_status(self, reference: str) -> PaymentStatus:
        """Return the current status for a known reference."""
        ...
