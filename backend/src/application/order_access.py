from datetime import datetime, timezone

from application.ports.shopping_store import CatalogLookup, OrderLookup
from domain.catalog import GiftCardProduct
from domain.ordering import Order


class ResourceNotFound(LookupError):
    pass


class ProductUnavailable(ValueError):
    pass


def get_owned_order(
    session: OrderLookup, order_id: str, *, user_id: str
) -> Order:
    order = session.get_order(order_id, user_id=user_id)
    if order is None:
        raise ResourceNotFound("Order not found.")
    return order


def get_purchasable_product(
    catalog: CatalogLookup, product_id: str, now: datetime
) -> GiftCardProduct:
    product = catalog.get_product(product_id)
    if product is not None and product.sale_has_ended(now):
        raise ProductUnavailable("The sale period for this gift card has ended.")
    if product is None or not product.can_be_purchased(now):
        raise ProductUnavailable("Gift card product is not available.")
    return product


def ensure_order_items_available(catalog: CatalogLookup, order: Order) -> None:
    now = datetime.now(timezone.utc)
    for line in order.items:
        get_purchasable_product(catalog, line.product_id, now)
