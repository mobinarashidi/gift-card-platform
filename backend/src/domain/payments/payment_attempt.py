from dataclasses import dataclass, replace
from typing import Optional

from domain.payments.payment_status import PaymentStatus


class PaymentConflict(ValueError):
    pass


@dataclass(frozen=True)
class PaymentAttempt:
    id: str
    order_id: str
    amount: int
    status: PaymentStatus = PaymentStatus.PENDING
    gateway_reference: Optional[str] = None

    def record_result(
        self, reference: str, status: PaymentStatus
    ) -> "PaymentAttempt":
        if self.status is not PaymentStatus.PENDING:
            return self
        if self.gateway_reference not in (None, reference):
            raise PaymentConflict("The gateway reference does not match the attempt.")
        return replace(self, status=status, gateway_reference=reference)
