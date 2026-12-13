from typing import Annotated

from fastapi import APIRouter, Body, status

from application.usecases.shopping import Shopping
from domain.catalog import GiftCardProduct
from domain.ordering import MAX_QUANTITY, Cart, Order


def create_shopping_router(shopping: Shopping) -> APIRouter:
    router = APIRouter(tags=["shopping"])

    @router.get("/catalog")
    def list_catalog() -> list[GiftCardProduct]:
        return shopping.list_products()

    @router.post("/carts", status_code=status.HTTP_201_CREATED)
    def create_cart() -> Cart:
        return shopping.create_cart()

    @router.get("/carts/{cart_id}")
    def get_cart(cart_id: str) -> Cart:
        return shopping.get_cart(cart_id)

    @router.put("/carts/{cart_id}/items/{product_id}")
    def set_cart_quantity(
        cart_id: str,
        product_id: str,
        quantity: Annotated[
            int, Body(embed=True, strict=True, gt=0, le=MAX_QUANTITY)
        ],
    ) -> Cart:
        return shopping.set_cart_quantity(cart_id, product_id, quantity)

    @router.delete("/carts/{cart_id}/items/{product_id}")
    def remove_cart_item(cart_id: str, product_id: str) -> Cart:
        return shopping.remove_cart_item(cart_id, product_id)

    @router.post(
        "/carts/{cart_id}/orders", status_code=status.HTTP_201_CREATED
    )
    def place_order(cart_id: str) -> Order:
        return shopping.place_order(cart_id)

    @router.get("/orders/{order_id}")
    def get_order(order_id: str) -> Order:
        return shopping.get_order(order_id)

    return router
