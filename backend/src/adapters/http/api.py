from fastapi import Depends, FastAPI, Request, Response, status
from fastapi.responses import JSONResponse

from adapters.http.identity import create_current_user, create_identity_router
from adapters.http.payments import create_payment_router
from adapters.http.shopping import create_shopping_router
from adapters.http.wallet import create_wallet_router
from application.application import Application
from application.ports.identity_store import (
    UsernameAlreadyRegistered,
    IdentityStoreUnavailable,
)
from application.ports.loyalty_store import LoyaltyStoreUnavailable
from application.ports.payment_gateway import GatewayMismatch
from application.ports.shopping_store import ShoppingStoreUnavailable
from application.usecases.identity import (
    AuthenticationRequired,
    InvalidCredentials,
    InvalidPassword,
)
from application.order_access import ProductUnavailable, ResourceNotFound
from domain.identity import InvalidUsername, UserAccount
from domain.loyalty import (
    InsufficientPoints, InvalidPoints, MAX_LOYALTY_DISCOUNT_PERCENT,
    MIN_PAYMENT_AFTER_DISCOUNT, TOMANS_PER_EARNED_POINT, TOMANS_PER_REDEEMED_POINT,
)
from domain.ordering import (
    EmptyCart, InvalidGiftNote, InvalidGiftRecipient, InvalidOrderAmount, InvalidOrderQuantity, InvalidQuantity,
    OrderNotPayable,
)
from domain.payments.payment_attempt import PaymentConflict


_ERROR_CODES = {
    AuthenticationRequired: status.HTTP_401_UNAUTHORIZED,
    InvalidCredentials: status.HTTP_401_UNAUTHORIZED,
    UsernameAlreadyRegistered: status.HTTP_409_CONFLICT,
    IdentityStoreUnavailable: status.HTTP_503_SERVICE_UNAVAILABLE,
    LoyaltyStoreUnavailable: status.HTTP_503_SERVICE_UNAVAILABLE,
    InvalidUsername: 422,
    InvalidPassword: 422,
    InsufficientPoints: status.HTTP_409_CONFLICT,
    InvalidPoints: 422,
    InvalidGiftNote: 422,
    InvalidGiftRecipient: 422,
    EmptyCart: status.HTTP_409_CONFLICT,
    ProductUnavailable: status.HTTP_409_CONFLICT,
    InvalidOrderAmount: status.HTTP_409_CONFLICT,
    InvalidOrderQuantity: status.HTTP_409_CONFLICT,
    OrderNotPayable: status.HTTP_409_CONFLICT,
    PaymentConflict: status.HTTP_409_CONFLICT,
    GatewayMismatch: status.HTTP_502_BAD_GATEWAY,
    InvalidQuantity: 422,
    ResourceNotFound: status.HTTP_404_NOT_FOUND,
    ShoppingStoreUnavailable: status.HTTP_503_SERVICE_UNAVAILABLE,
}


def api_error(_request: Request, error: Exception) -> JSONResponse:
    headers = {"WWW-Authenticate": "Bearer"} if isinstance(
        error, AuthenticationRequired
    ) else None
    return JSONResponse(
        status_code=_ERROR_CODES[type(error)],
        content={"detail": str(error)},
        headers=headers,
    )


def create_http_app(application: Application) -> FastAPI:
    app = FastAPI(title="Gift Card Platform")
    current_user = create_current_user(application.identity)
    app.include_router(create_identity_router(application.identity))
    app.include_router(create_payment_router(application.payments, current_user))
    app.include_router(create_shopping_router(application.shopping, current_user))
    app.include_router(create_wallet_router(application.wallet, current_user))
    for error_type in _ERROR_CODES:
        app.add_exception_handler(error_type, api_error)

    @app.get("/loyalty/policy", tags=["loyalty"])
    def loyalty_policy() -> dict[str, int]:
        return {
            "tomans_per_earned_point": TOMANS_PER_EARNED_POINT,
            "tomans_per_redeemed_point": TOMANS_PER_REDEEMED_POINT,
            "max_discount_percent": MAX_LOYALTY_DISCOUNT_PERCENT,
            "min_payment_after_discount": MIN_PAYMENT_AFTER_DISCOUNT,
        }

    @app.get("/loyalty/me", tags=["loyalty"])
    def loyalty(user: UserAccount = Depends(current_user)) -> dict[str, int]:
        return {"available_points": application.available_points(user.id)}

    @app.get(
        "/health",
        tags=["health"],
        responses={503: {"description": "Storage is unavailable"}},
    )
    def health(response: Response) -> dict[str, str]:
        if not application.is_ready():
            response.status_code = status.HTTP_503_SERVICE_UNAVAILABLE
            return {"status": "unavailable"}
        return {"status": "ready"}

    return app
