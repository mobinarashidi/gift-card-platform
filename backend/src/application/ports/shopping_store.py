from contextlib import AbstractContextManager
from typing import Optional, Protocol

from domain.catalog import GiftCardProduct
from domain.ordering import Cart, Order


class ShoppingStoreUnavailable(RuntimeError):
    pass


class ShoppingSession(Protocol):
    def list_products(self) -> list[GiftCardProduct]: ...
    def get_product(self, product_id: str) -> Optional[GiftCardProduct]: ...
    def get_cart(self, cart_id: str) -> Optional[Cart]: ...
    def save_cart(self, cart: Cart) -> None: ...
    def get_order(self, order_id: str) -> Optional[Order]: ...
    def add_order(self, order: Order) -> None: ...


class ShoppingStore(Protocol):
    def transaction(
        self, *, write: bool = False
    ) -> AbstractContextManager[ShoppingSession]: ...
