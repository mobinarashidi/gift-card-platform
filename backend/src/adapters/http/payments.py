from typing import Callable

from fastapi import APIRouter, Depends, status

from application.usecases.payments import Payments
from domain.identity import UserAccount
from domain.payments.payment_attempt import PaymentAttempt


def create_payment_router(
    payments: Payments, current_user: Callable[..., UserAccount]
) -> APIRouter:
    router = APIRouter(prefix="/orders/{order_id}/payments", tags=["payments"])
    owner = Depends(current_user)

    @router.post("", status_code=status.HTTP_201_CREATED)
    def start(order_id: str, user: UserAccount = owner) -> PaymentAttempt:
        return payments.start(order_id, user_id=user.id)

    @router.get("")
    def list_attempts(
        order_id: str, user: UserAccount = owner
    ) -> list[PaymentAttempt]:
        return payments.list_attempts(order_id, user_id=user.id)

    @router.post("/{attempt_id}/verify")
    def verify(
        order_id: str, attempt_id: str, user: UserAccount = owner
    ) -> PaymentAttempt:
        return payments.verify(order_id, attempt_id, user_id=user.id)

    return router
