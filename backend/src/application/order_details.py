from dataclasses import dataclass
from datetime import datetime, timezone

from domain.fulfillment import IssuedGiftCard
from domain.ordering import Order, OrderStatus


@dataclass(frozen=True)
class OrderSummary:
    id: str
    status: OrderStatus
    total_amount: int
    card_count: int


@dataclass(frozen=True)
class PurchasedCard:
    card: IssuedGiftCard
    title: str
    unit_price: int
    gift_note: str | None
    design_id: str
    gift_recipient: str | None


@dataclass(frozen=True)
class DeliveredCard:
    code: str
    product_id: str
    unit_number: int
    expires_at: datetime
    status: str
    unit_price: int
    gift_note: str | None
    design_id: str
    gift_recipient: str | None

    @classmethod
    def from_card(
        cls, card: IssuedGiftCard, unit_price: int, gift_note: str | None,
        design_id: str, gift_recipient: str | None, now: datetime,
    ) -> "DeliveredCard":
        return cls(
            card.code, card.product_id, card.unit_number, card.expires_at,
            card.status_at(now), unit_price, gift_note, design_id, gift_recipient,
        )


@dataclass(frozen=True)
class PurchasedCardDetails:
    card: DeliveredCard
    order_id: str
    title: str


@dataclass(frozen=True)
class OrderItemDetails:
    product_id: str
    quantity: int
    unit_price: int
    design_id: str
    design_fee: int


@dataclass(frozen=True)
class OrderDetails:
    id: str
    cart_id: str
    items: tuple[OrderItemDetails, ...]
    total_amount: int
    status: OrderStatus
    cards: tuple[DeliveredCard, ...]
    points_to_redeem: int
    discount_amount: int
    subtotal_amount: int
    gift_note: str | None
    gift_note_fee: int
    design_fee_total: int
    gift_recipient: str | None

    @classmethod
    def from_order(
        cls, order: Order, cards: tuple[IssuedGiftCard, ...] = ()
    ) -> "OrderDetails":
        now = datetime.now(timezone.utc)
        lines = {line.product_id: line for line in order.items}
        return cls(
            order.id, order.cart_id,
            tuple(
                OrderItemDetails(
                    item.product_id, item.quantity, item.unit_price,
                    item.design_id, item.design_fee,
                )
                for item in order.items
            ),
            order.total_amount, order.status,
            tuple(
                DeliveredCard.from_card(
                    card, lines[card.product_id].unit_price, order.gift_note,
                    lines[card.product_id].design_id, order.gift_recipient, now,
                )
                for card in cards
            ),
            order.points_to_redeem, order.discount_amount, order.subtotal_amount,
            order.gift_note, order.gift_note_fee, order.design_fee_total, order.gift_recipient,
        )
