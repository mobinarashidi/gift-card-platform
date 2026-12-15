from dataclasses import dataclass, replace
from enum import Enum

MAX_QUANTITY = 2**63 - 1
MAX_ORDER_AMOUNT = 2**63 - 1
MAX_CARDS_PER_ORDER = 1_000
GIFT_NOTE_FEE = 5_000
MAX_GIFT_NOTE_LENGTH = 180
MAX_GIFT_RECIPIENT_LENGTH = 80


class EmptyCart(ValueError):
    pass


class InvalidQuantity(ValueError):
    pass


class InvalidOrderQuantity(ValueError):
    pass


class InvalidGiftNote(ValueError):
    pass


class InvalidGiftRecipient(ValueError):
    pass


class OrderNotPayable(ValueError):
    pass


class InvalidOrderAmount(ValueError):
    pass


@dataclass(frozen=True)
class CartItem:
    product_id: str
    quantity: int

    def __post_init__(self) -> None:
        if type(self.quantity) is not int or not 0 < self.quantity <= MAX_QUANTITY:
            raise InvalidQuantity("Quantity must be a supported positive integer.")


@dataclass(frozen=True)
class Cart:
    id: str
    owner_id: str
    items: tuple[CartItem, ...] = ()

    def set_quantity(self, product_id: str, quantity: int) -> "Cart":
        for item in self.items:
            if item.product_id == product_id:
                return self._replace_item(replace(item, quantity=quantity))
        return replace(self, items=self.items + (CartItem(product_id, quantity),))

    def _replace_item(self, item: CartItem) -> "Cart":
        return replace(self, items=tuple(
            item if line.product_id == item.product_id else line for line in self.items
        ))

    def remove_item(self, product_id: str) -> "Cart":
        items = tuple(
            item for item in self.items if item.product_id != product_id
        )
        return replace(self, items=items)

    def clear(self) -> "Cart":
        return replace(self, items=())


class OrderStatus(str, Enum):
    PENDING_PAYMENT = "pending_payment"
    PAID = "paid"


@dataclass(frozen=True)
class OrderLine:
    product_id: str
    quantity: int
    unit_price: int
    # Historical orders may still have a paid design.
    design_id: str = "standard"
    design_fee: int = 0

    def __post_init__(self) -> None:
        if type(self.quantity) is not int or not 0 < self.quantity <= MAX_QUANTITY:
            raise InvalidQuantity("An order line must have a supported positive quantity.")
        if self.unit_price <= 0:
            raise InvalidOrderAmount("The unit price must be positive.")


@dataclass(frozen=True)
class Order:
    id: str
    cart_id: str
    items: tuple[OrderLine, ...]
    total_amount: int
    status: OrderStatus
    points_to_redeem: int = 0
    gift_note: str | None = None
    gift_note_fee: int = 0
    gift_recipient: str | None = None

    @property
    def subtotal_amount(self) -> int:
        return sum(item.quantity * item.unit_price for item in self.items)

    @property
    def discount_amount(self) -> int:
        return self.subtotal_amount + self.design_fee_total - self.loyalty_eligible_amount

    @property
    def design_fee_total(self) -> int:
        return sum(item.quantity * item.design_fee for item in self.items)

    @property
    def loyalty_eligible_amount(self) -> int:
        return self.total_amount - self.gift_note_fee

    @classmethod
    def place(
        cls, order_id: str, cart: Cart, unit_prices: dict[str, int],
        *, points_to_redeem: int = 0, discount_amount: int = 0,
        gift_note: str | None = None,
        gift_recipient: str | None = None,
    ) -> "Order":
        if not cart.items:
            raise EmptyCart("Cannot place an order from an empty cart.")
        items = tuple(
            OrderLine(item.product_id, item.quantity, unit_prices[item.product_id])
            for item in cart.items
        )
        subtotal = sum(item.quantity * item.unit_price for item in items)
        if not 0 <= discount_amount < subtotal:
            raise InvalidOrderAmount(
                "The discount must leave a positive amount to pay."
            )
        if gift_note is not None:
            gift_note = gift_note.strip()
            if not gift_note or len(gift_note) > MAX_GIFT_NOTE_LENGTH:
                raise InvalidGiftNote(
                    f"A gift note must contain 1 to {MAX_GIFT_NOTE_LENGTH} characters."
                )
        if gift_recipient is not None:
            gift_recipient = gift_recipient.strip() or None
            if gift_recipient and (
                len(gift_recipient) > MAX_GIFT_RECIPIENT_LENGTH or "\n" in gift_recipient or "\r" in gift_recipient
            ):
                raise InvalidGiftRecipient(
                    f"The recipient name must be one line of at most {MAX_GIFT_RECIPIENT_LENGTH} characters."
                )
        note_fee = GIFT_NOTE_FEE if gift_note is not None else 0
        total = subtotal - discount_amount + note_fee
        if total > MAX_ORDER_AMOUNT:
            raise InvalidOrderAmount("Order total exceeds the supported amount.")
        order = cls(
            order_id, cart.id, items, total, OrderStatus.PENDING_PAYMENT,
            points_to_redeem, gift_note, note_fee, gift_recipient,
        )
        order.ensure_payable()
        return order

    def ensure_payable(self) -> None:
        if self.status is not OrderStatus.PENDING_PAYMENT:
            raise OrderNotPayable("This order has already been paid.")
        if sum(item.quantity for item in self.items) > MAX_CARDS_PER_ORDER:
            raise InvalidOrderQuantity(
                f"An order can contain at most {MAX_CARDS_PER_ORDER} cards."
            )

    def mark_paid(self, amount: int) -> "Order":
        self.ensure_payable()
        if amount != self.total_amount:
            raise InvalidOrderAmount("The payment amount does not match the order.")
        return replace(self, status=OrderStatus.PAID)
