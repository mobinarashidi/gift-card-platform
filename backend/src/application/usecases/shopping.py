from dataclasses import dataclass
from datetime import datetime, timezone
from uuid import uuid4

from application.order_access import ProductUnavailable, ResourceNotFound, get_owned_order
from application.order_details import DeliveredCard, OrderDetails, OrderSummary, PurchasedCardDetails
from application.ports.shopping_store import ShoppingSession, TransactionStore
from domain.catalog import GiftCardProduct
from domain.ordering import Cart, EmptyCart, GIFT_NOTE_FEE, MAX_GIFT_NOTE_LENGTH, MAX_GIFT_RECIPIENT_LENGTH, Order


@dataclass(frozen=True)
class CatalogProduct:
    id: str
    title: str
    price: int
    active: bool
    sale_ends_at: datetime
    expired: bool


@dataclass(frozen=True)
class CartQuote:
    subtotal_amount: int
    points_to_redeem: int
    discount_amount: int
    total_amount: int
    gift_note_option_fee: int = GIFT_NOTE_FEE
    max_gift_note_length: int = MAX_GIFT_NOTE_LENGTH
    max_gift_recipient_length: int = MAX_GIFT_RECIPIENT_LENGTH



class Shopping:
    def __init__(self, store: TransactionStore[ShoppingSession]) -> None:
        self._store = store

    def list_products(self) -> list[CatalogProduct]:
        with self._store.transaction() as session:
            now = datetime.now(timezone.utc)
            return [
                CatalogProduct(
                    product.id, product.title, product.price, product.active,
                    product.sale_ends_at, product.sale_has_ended(now),
                )
                for product in session.list_products()
                if product.active
            ]

    def create_cart(self, *, user_id: str) -> Cart:
        cart = Cart(id=str(uuid4()), owner_id=user_id)
        with self._store.transaction(write=True) as session:
            session.add_cart(cart)
        return cart

    def get_cart(self, cart_id: str, *, user_id: str) -> Cart:
        with self._store.transaction() as session:
            return self._get_cart(session, cart_id, user_id=user_id)

    def set_cart_quantity(
        self, cart_id: str, product_id: str, quantity: int, *, user_id: str
    ) -> Cart:
        with self._store.transaction(write=True) as session:
            cart = self._get_cart(session, cart_id, user_id=user_id)
            self._get_available_product(session, product_id)
            cart = cart.set_quantity(product_id, quantity)
            session.save_cart(cart)
            return cart

    def remove_cart_item(
        self, cart_id: str, product_id: str, *, user_id: str
    ) -> Cart:
        with self._store.transaction(write=True) as session:
            cart = self._get_cart(session, cart_id, user_id=user_id)
            cart = cart.remove_item(product_id)
            session.save_cart(cart)
            return cart

    def quote(self, cart_id: str, *, user_id: str) -> CartQuote:
        with self._store.transaction() as session:
            cart = self._get_cart(session, cart_id, user_id=user_id)
            _, quote = self._price_cart(session, cart, use_loyalty=True)
            return quote

    def place_order(
        self, cart_id: str, *, user_id: str, use_loyalty: bool = False,
        gift_note: str | None = None,
        gift_recipient: str | None = None,
    ) -> Order:
        with self._store.transaction(write=True) as session:
            cart = self._get_cart(session, cart_id, user_id=user_id)
            prices, quote = self._price_cart(session, cart, use_loyalty=use_loyalty)
            order = Order.place(
                str(uuid4()), cart, prices,
                points_to_redeem=quote.points_to_redeem,
                discount_amount=quote.discount_amount,
                gift_note=gift_note, gift_recipient=gift_recipient,
            )
            session.add_order(order)
            session.save_cart(cart.clear())
            return order

    def _price_cart(
        self, session: ShoppingSession, cart: Cart, *, use_loyalty: bool
    ) -> tuple[dict[str, int], CartQuote]:
        if not cart.items:
            raise EmptyCart("Cannot place an order from an empty cart.")
        prices = {
            item.product_id: self._get_available_product(
                session, item.product_id
            ).price
            for item in cart.items
        }
        subtotal = sum(prices[item.product_id] * item.quantity for item in cart.items)
        points, discount = (0, 0)
        if use_loyalty:
            account = session.get_loyalty_account(cart.owner_id)
            points, discount = account.max_redemption(subtotal)
        return prices, CartQuote(subtotal, points, discount, subtotal - discount)

    def list_orders(self, user_id: str) -> list[OrderSummary]:
        with self._store.transaction() as session:
            return session.list_orders(user_id)

    def get_order(self, order_id: str, *, user_id: str) -> OrderDetails:
        with self._store.transaction() as session:
            order = get_owned_order(session, order_id, user_id=user_id)
            return OrderDetails.from_order(order, session.list_cards(order.id))

    def list_purchased_cards(self, user_id: str) -> list[PurchasedCardDetails]:
        with self._store.transaction() as session:
            now = datetime.now(timezone.utc)
            return [
                PurchasedCardDetails(
                    DeliveredCard.from_card(
                        item.card, item.unit_price, item.gift_note, item.design_id,
                        item.gift_recipient, now
                    ),
                    item.card.order_id, item.title,
                )
                for item in session.list_purchased_cards(user_id)
            ]

    @staticmethod
    def _get_cart(
        session: ShoppingSession, cart_id: str, *, user_id: str
    ) -> Cart:
        cart = session.get_cart(cart_id, user_id=user_id)
        if cart is None:
            raise ResourceNotFound("Cart not found.")
        return cart

    @staticmethod
    def _get_available_product(
        session: ShoppingSession, product_id: str
    ) -> GiftCardProduct:
        product = session.get_product(product_id)
        now = datetime.now(timezone.utc)
        if product is not None and product.sale_has_ended(now):
            raise ProductUnavailable("The sale period for this gift card has ended.")
        if product is None or not product.can_be_purchased(now):
            raise ProductUnavailable("Gift card product is not available.")
        return product
