from application.ports.payment_gateway import GatewayMismatch
from domain.payments.payment_status import PaymentStatus


class SimulatedPaymentGateway:
    def __init__(self, status: PaymentStatus = PaymentStatus.PENDING) -> None:
        self._status = status
        self._amounts: dict[str, int] = {}

    def start_payment(self, attempt_id: str, amount: int) -> str:
        reference = f"sim-{attempt_id}"
        original_amount = self._amounts.setdefault(reference, amount)
        if original_amount != amount:
            raise ValueError("The payment attempt already has a different amount.")
        return reference

    def get_status(self, reference: str) -> PaymentStatus:
        if reference not in self._amounts:
            raise KeyError(reference)
        return self._status

    def verify_payment(self, reference: str, amount: int) -> PaymentStatus:
        if self._amounts.get(reference) != amount:
            raise GatewayMismatch("The gateway amount does not match the attempt.")
        return self.get_status(reference)
