from typing import Annotated, Callable

from fastapi import APIRouter, Body, Depends, status

from application.usecases.order_details import OrderDetails
from application.usecases.shopping import Shopping
from domain.catalog import GiftCardProduct
from domain.identity import UserAccount
from domain.ordering import MAX_QUANTITY, Cart


def create_shopping_router(
    shopping: Shopping, current_user: Callable[..., UserAccount]
) -> APIRouter:
    router = APIRouter(tags=["shopping"])
    owner = Depends(current_user)

    @router.get("/catalog")
    def list_catalog() -> list[GiftCardProduct]:
        return shopping.list_products()

    @router.post("/carts", status_code=status.HTTP_201_CREATED)
    def create_cart(user: UserAccount = owner) -> Cart:
        return shopping.create_cart(user_id=user.id)

    @router.get("/carts/{cart_id}")
    def get_cart(cart_id: str, user: UserAccount = owner) -> Cart:
        return shopping.get_cart(cart_id, user_id=user.id)

    @router.put("/carts/{cart_id}/items/{product_id}")
    def set_cart_quantity(
        cart_id: str,
        product_id: str,
        quantity: Annotated[
            int, Body(embed=True, strict=True, gt=0, le=MAX_QUANTITY)
        ],
        user: UserAccount = owner,
    ) -> Cart:
        return shopping.set_cart_quantity(
            cart_id, product_id, quantity, user_id=user.id
        )

    @router.delete("/carts/{cart_id}/items/{product_id}")
    def remove_cart_item(
        cart_id: str, product_id: str, user: UserAccount = owner
    ) -> Cart:
        return shopping.remove_cart_item(cart_id, product_id, user_id=user.id)

    @router.post(
        "/carts/{cart_id}/orders", status_code=status.HTTP_201_CREATED
    )
    def place_order(
        cart_id: str,
        points_to_redeem: Annotated[int, Body(embed=True, strict=True, ge=0)] = 0,
        user: UserAccount = owner,
    ) -> OrderDetails:
        order = shopping.place_order(
            cart_id, user_id=user.id, points_to_redeem=points_to_redeem
        )
        return OrderDetails.from_order(order)

    @router.get("/orders/{order_id}")
    def get_order(order_id: str, user: UserAccount = owner) -> OrderDetails:
        return shopping.get_order(order_id, user_id=user.id)

    return router
