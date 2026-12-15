from dataclasses import dataclass
from typing import Callable

from fastapi import APIRouter, Depends, status

from application.usecases.payments import Payments
from domain.identity import UserAccount
from domain.payments.payment_attempt import PaymentAttempt
from domain.payments.payment_status import PaymentStatus


@dataclass(frozen=True)
class PaymentResponse:
    id: str
    order_id: str
    amount: int
    status: PaymentStatus
    gateway_reference: str | None

    @classmethod
    def from_attempt(cls, attempt: PaymentAttempt) -> "PaymentResponse":
        return cls(
            attempt.id, attempt.order_id, attempt.amount,
            attempt.status, attempt.gateway_reference,
        )


def create_payment_router(
    payments: Payments, current_user: Callable[..., UserAccount]
) -> APIRouter:
    router = APIRouter(prefix="/orders/{order_id}/payments", tags=["payments"])
    owner = Depends(current_user)

    @router.post("", status_code=status.HTTP_201_CREATED)
    def start(order_id: str, user: UserAccount = owner) -> PaymentResponse:
        return PaymentResponse.from_attempt(payments.start(order_id, user_id=user.id))

    @router.post("/wallet")
    def pay_with_wallet(order_id: str, user: UserAccount = owner) -> PaymentResponse:
        return PaymentResponse.from_attempt(payments.pay_with_wallet(order_id, user_id=user.id))

    @router.get("")
    def list_attempts(
        order_id: str, user: UserAccount = owner
    ) -> list[PaymentResponse]:
        return [
            PaymentResponse.from_attempt(attempt)
            for attempt in payments.list_attempts(order_id, user_id=user.id)
        ]

    @router.post("/{attempt_id}/verify")
    def verify(
        order_id: str, attempt_id: str, user: UserAccount = owner
    ) -> PaymentResponse:
        attempt = payments.verify(order_id, attempt_id, user_id=user.id)
        return PaymentResponse.from_attempt(attempt)

    return router
