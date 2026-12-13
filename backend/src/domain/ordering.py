from dataclasses import dataclass, replace
from enum import Enum


MAX_QUANTITY = 2**63 - 1
MAX_ORDER_AMOUNT = 2**63 - 1
MAX_CARDS_PER_ORDER = 1_000


class EmptyCart(ValueError):
    pass


class InvalidQuantity(ValueError):
    pass


class InvalidOrderQuantity(ValueError):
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
        cart = self.remove_item(product_id)
        item = CartItem(product_id, quantity)
        return replace(cart, items=cart.items + (item,))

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

    def __post_init__(self) -> None:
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

    @property
    def subtotal_amount(self) -> int:
        return sum(item.quantity * item.unit_price for item in self.items)

    @property
    def discount_amount(self) -> int:
        return self.subtotal_amount - self.total_amount

    @classmethod
    def place(
        cls, order_id: str, cart: Cart, unit_prices: dict[str, int],
        *, points_to_redeem: int = 0, discount_amount: int = 0,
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
        total = subtotal - discount_amount
        if total > MAX_ORDER_AMOUNT:
            raise InvalidOrderAmount("Order total exceeds the supported amount.")
        order = cls(
            order_id, cart.id, items, total, OrderStatus.PENDING_PAYMENT,
            points_to_redeem,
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
