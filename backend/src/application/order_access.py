from datetime import datetime, timezone

from application.ports.shopping_store import CatalogLookup, OrderLookup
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


def ensure_order_items_not_expired(session: CatalogLookup, order: Order) -> None:
    now = datetime.now(timezone.utc)
    for line in order.items:
        product = session.get_product(line.product_id)
        if product is not None and product.sale_has_ended(now):
            raise ProductUnavailable("A gift card in this order is past its sale deadline.")
