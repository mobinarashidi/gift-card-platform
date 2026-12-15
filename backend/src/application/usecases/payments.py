from datetime import datetime, timezone
from secrets import token_urlsafe
from uuid import uuid4

from application.ports.payment_gateway import GatewayUnavailable, PaymentGateway
from application.ports.shopping_store import PaymentSession, TransactionStore
from application.order_access import (
    ResourceNotFound, ensure_order_items_not_expired, get_owned_order,
)
from domain.fulfillment import issue_cards
from domain.loyalty import LoyaltyAccount
from domain.ordering import Order, OrderStatus
from domain.payments.payment_attempt import PaymentAttempt, PaymentConflict
from domain.payments.payment_status import PaymentStatus
from domain.wallet import InsufficientWalletFunds


class Payments:
    def __init__(self, store: TransactionStore[PaymentSession], gateway: PaymentGateway) -> None:
        self._store = store
        self._gateway = gateway

    def start(self, order_id: str, *, user_id: str) -> PaymentAttempt:
        with self._store.transaction(write=True) as session:
            order = get_owned_order(session, order_id, user_id=user_id)
            order.ensure_payable()
            ensure_order_items_not_expired(session, order)
            if session.has_pending_attempt(order.id):
                raise PaymentConflict("An attempt is already awaiting a result.")
            attempt = PaymentAttempt(str(uuid4()), order.id, order.total_amount)
            if order.points_to_redeem:
                # The pending attempt and immutable order record the reservation.
                account = session.get_loyalty_account(user_id)
                session.save_loyalty_account(
                    account.reserve(order.points_to_redeem)
                )
            session.add_attempt(attempt)

        return self._sync_gateway(attempt, user_id=user_id, verify=False)

    def pay_with_wallet(self, order_id: str, *, user_id: str) -> PaymentAttempt:
        with self._store.transaction(write=True) as session:
            order = get_owned_order(session, order_id, user_id=user_id)
            if order.status is OrderStatus.PAID:
                for attempt in session.list_attempts(order_id):
                    if attempt.status is PaymentStatus.SUCCEEDED:
                        return attempt
            order.ensure_payable()
            ensure_order_items_not_expired(session, order)
            if session.has_pending_attempt(order.id):
                raise PaymentConflict("Resolve the existing payment attempt first.")

            attempt_id = str(uuid4())
            wallet = session.get_wallet(user_id)
            try:
                funded_wallet = wallet.debit(order.total_amount)
            except InsufficientWalletFunds:
                failed = PaymentAttempt(
                    attempt_id, order.id, order.total_amount, PaymentStatus.FAILED
                )
                session.add_attempt(failed)
                return failed

            account = session.get_loyalty_account(user_id)
            account = account.reserve(order.points_to_redeem)
            succeeded = PaymentAttempt(
                attempt_id, order.id, order.total_amount, PaymentStatus.SUCCEEDED
            )
            session.save_wallet(funded_wallet)
            self._complete_order(session, order, succeeded, account)
            session.add_attempt(succeeded)
            return succeeded

    def list_attempts(
        self, order_id: str, *, user_id: str
    ) -> list[PaymentAttempt]:
        with self._store.transaction() as session:
            get_owned_order(session, order_id, user_id=user_id)
            return session.list_attempts(order_id)

    def verify(
        self, order_id: str, attempt_id: str, *, user_id: str
    ) -> PaymentAttempt:
        with self._store.transaction() as session:
            get_owned_order(session, order_id, user_id=user_id)
            attempt = self._get_attempt(session, order_id, attempt_id)
        if attempt.status is not PaymentStatus.PENDING:
            return attempt

        return self._sync_gateway(attempt, user_id=user_id, verify=True)

    def _sync_gateway(
        self, attempt: PaymentAttempt, *, user_id: str, verify: bool
    ) -> PaymentAttempt:
        try:
            # Starting the same ID is idempotent and can resume an interrupted start.
            reference = self._gateway.start_payment(attempt.id, attempt.amount)
            outcome = (
                self._gateway.verify_payment(reference, attempt.amount)
                if verify else PaymentStatus.PENDING
            )
        except GatewayUnavailable:
            with self._store.transaction() as session:
                return self._get_attempt(session, attempt.order_id, attempt.id)

        with self._store.transaction(write=True) as session:
            order = get_owned_order(session, attempt.order_id, user_id=user_id)
            current = self._get_attempt(session, order.id, attempt.id)
            if current.status is not PaymentStatus.PENDING:
                return current

            updated = current.record_result(reference, outcome)
            if updated.status is PaymentStatus.SUCCEEDED:
                account = session.get_loyalty_account(user_id)
                self._complete_order(session, order, updated, account)
            elif updated.status is PaymentStatus.FAILED and order.points_to_redeem:
                account = session.get_loyalty_account(user_id)
                session.save_loyalty_account(
                    account.release(order.points_to_redeem)
                )
            session.save_attempt(updated)
            return updated

    @staticmethod
    def _complete_order(
        session: PaymentSession, order: Order, attempt: PaymentAttempt,
        account: LoyaltyAccount,
    ) -> None:
        paid_order = order.mark_paid(attempt.amount)
        cards = issue_cards(
            paid_order.id,
            ((item.product_id, item.quantity) for item in paid_order.items),
            datetime.now(timezone.utc),
            lambda: token_urlsafe(24),
        )
        session.save_order_status(paid_order)
        session.add_cards(cards)
        session.save_loyalty_account(account.earn_for(paid_order.loyalty_eligible_amount))

    @staticmethod
    def _get_attempt(
        session: PaymentSession, order_id: str, attempt_id: str
    ) -> PaymentAttempt:
        attempt = session.get_attempt(order_id, attempt_id)
        if attempt is None:
            raise ResourceNotFound("Payment attempt not found.")
        return attempt

