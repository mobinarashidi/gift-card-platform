from dataclasses import dataclass
from typing import Annotated, Callable

from fastapi import APIRouter, Body, Depends, status
from pydantic import BaseModel, ConfigDict, StrictBool

from application.order_details import OrderDetails, OrderSummary, PurchasedCardDetails
from application.usecases.shopping import CatalogProduct, CartQuote, Shopping
from domain.identity import UserAccount
from domain.ordering import MAX_QUANTITY, Cart


@dataclass(frozen=True)
class CartItemResponse:
    product_id: str
    quantity: int


@dataclass(frozen=True)
class CartResponse:
    id: str
    owner_id: str
    items: tuple[CartItemResponse, ...]

    @classmethod
    def from_cart(cls, cart: Cart) -> "CartResponse":
        return cls(cart.id, cart.owner_id, tuple(
            CartItemResponse(item.product_id, item.quantity) for item in cart.items
        ))


class CheckoutRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    use_loyalty: StrictBool = False
    gift_note: str | None = None
    gift_recipient: str | None = None


def create_shopping_router(
    shopping: Shopping, current_user: Callable[..., UserAccount]
) -> APIRouter:
    router = APIRouter(tags=["shopping"])
    owner = Depends(current_user)

    @router.get("/catalog")
    def list_catalog() -> list[CatalogProduct]:
        return shopping.list_products()

    @router.post("/carts", status_code=status.HTTP_201_CREATED)
    def create_cart(user: UserAccount = owner) -> CartResponse:
        return CartResponse.from_cart(shopping.create_cart(user_id=user.id))

    @router.get("/carts/{cart_id}")
    def get_cart(cart_id: str, user: UserAccount = owner) -> CartResponse:
        return CartResponse.from_cart(shopping.get_cart(cart_id, user_id=user.id))

    @router.put("/carts/{cart_id}/items/{product_id}")
    def set_cart_quantity(
        cart_id: str,
        product_id: str,
        quantity: Annotated[
            int, Body(embed=True, strict=True, gt=0, le=MAX_QUANTITY)
        ],
        user: UserAccount = owner,
    ) -> CartResponse:
        cart = shopping.set_cart_quantity(cart_id, product_id, quantity, user_id=user.id)
        return CartResponse.from_cart(cart)

    @router.delete("/carts/{cart_id}/items/{product_id}")
    def remove_cart_item(
        cart_id: str, product_id: str, user: UserAccount = owner
    ) -> CartResponse:
        return CartResponse.from_cart(shopping.remove_cart_item(cart_id, product_id, user_id=user.id))

    @router.get("/carts/{cart_id}/quote")
    def quote(cart_id: str, user: UserAccount = owner) -> CartQuote:
        return shopping.quote(cart_id, user_id=user.id)

    @router.post(
        "/carts/{cart_id}/orders", status_code=status.HTTP_201_CREATED
    )
    def place_order(
        cart_id: str,
        request: CheckoutRequest | None = None,
        user: UserAccount = owner,
    ) -> OrderDetails:
        order = shopping.place_order(
            cart_id, user_id=user.id, use_loyalty=request.use_loyalty if request else False,
            gift_note=request.gift_note if request else None,
            gift_recipient=request.gift_recipient if request else None,
        )
        return OrderDetails.from_order(order)

    @router.get("/orders")
    def list_orders(user: UserAccount = owner) -> list[OrderSummary]:
        return shopping.list_orders(user.id)

    @router.get("/orders/{order_id}")
    def get_order(order_id: str, user: UserAccount = owner) -> OrderDetails:
        return shopping.get_order(order_id, user_id=user.id)

    @router.get("/cards/me")
    def list_purchased_cards(user: UserAccount = owner) -> list[PurchasedCardDetails]:
        return shopping.list_purchased_cards(user.id)

    return router
