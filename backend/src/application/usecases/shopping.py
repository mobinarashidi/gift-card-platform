from uuid import uuid4

from application.ports.shopping_store import ShoppingSession, ShoppingStore
from application.usecases.order_details import OrderDetails
from domain.catalog import GiftCardProduct
from domain.loyalty import LoyaltyAccount
from domain.ordering import Cart, Order


class ResourceNotFound(LookupError):
    pass


class ProductUnavailable(ValueError):
    pass


def get_owned_order(
    session: ShoppingSession, order_id: str, *, user_id: str
) -> Order:
    order = session.get_order(order_id, user_id=user_id)
    if order is None:
        raise ResourceNotFound("Order not found.")
    return order


class Shopping:
    def __init__(self, store: ShoppingStore) -> None:
        self._store = store

    def list_products(self) -> list[GiftCardProduct]:
        with self._store.transaction() as session:
            return [
                product for product in session.list_products()
                if product.can_be_purchased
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

    def place_order(
        self, cart_id: str, *, user_id: str, points_to_redeem: int = 0
    ) -> Order:
        with self._store.transaction(write=True) as session:
            cart = self._get_cart(session, cart_id, user_id=user_id)
            prices = {
                item.product_id: self._get_available_product(
                    session, item.product_id
                ).price
                for item in cart.items
            }
            account = (
                session.get_loyalty_account(user_id)
                if points_to_redeem else LoyaltyAccount(user_id)
            )
            order = Order.place(
                str(uuid4()), cart, prices,
                points_to_redeem=points_to_redeem,
                discount_amount=account.discount_for(points_to_redeem),
            )
            session.add_order(order)
            session.save_cart(cart.clear())
            return order

    def get_order(self, order_id: str, *, user_id: str) -> OrderDetails:
        with self._store.transaction() as session:
            order = get_owned_order(session, order_id, user_id=user_id)
            return OrderDetails.from_order(order, session.list_cards(order.id))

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
        if product is None or not product.can_be_purchased:
            raise ProductUnavailable("Gift card product is not available.")
        return product
