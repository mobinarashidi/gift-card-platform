from dataclasses import dataclass
from datetime import datetime, timezone

from domain.fulfillment import IssuedGiftCard
from domain.ordering import Order, OrderLine, OrderStatus


@dataclass(frozen=True)
class DeliveredCard:
    code: str
    product_id: str
    unit_number: int
    expires_at: datetime
    status: str


@dataclass(frozen=True)
class OrderDetails:
    id: str
    cart_id: str
    items: tuple[OrderLine, ...]
    total_amount: int
    status: OrderStatus
    cards: tuple[DeliveredCard, ...]
    points_to_redeem: int
    discount_amount: int
    subtotal_amount: int

    @classmethod
    def from_order(
        cls, order: Order, cards: tuple[IssuedGiftCard, ...] = ()
    ) -> "OrderDetails":
        now = datetime.now(timezone.utc)
        return cls(
            order.id, order.cart_id, order.items, order.total_amount, order.status,
            tuple(
                DeliveredCard(
                    card.code, card.product_id, card.unit_number,
                    card.expires_at, card.status_at(now),
                )
                for card in cards
            ),
            order.points_to_redeem,
            order.discount_amount,
            order.subtotal_amount,
        )
