from fastapi import FastAPI, Request, Response, status
from fastapi.responses import JSONResponse

from adapters.http.shopping import create_shopping_router

from application.application import Application
from application.ports.shopping_store import ShoppingStoreUnavailable
from application.usecases.shopping import ProductUnavailable, ResourceNotFound
from domain.ordering import EmptyCart, InvalidOrderAmount, InvalidQuantity


_ERROR_CODES = {
    EmptyCart: status.HTTP_409_CONFLICT,
    ProductUnavailable: status.HTTP_409_CONFLICT,
    InvalidOrderAmount: status.HTTP_409_CONFLICT,
    InvalidQuantity: 422,
    ResourceNotFound: status.HTTP_404_NOT_FOUND,
    ShoppingStoreUnavailable: status.HTTP_503_SERVICE_UNAVAILABLE,
}


def shopping_error(_request: Request, error: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=_ERROR_CODES[type(error)], content={"detail": str(error)}
    )


def create_http_app(application: Application) -> FastAPI:
    app = FastAPI(title="Gift Card Platform")
    app.include_router(create_shopping_router(application.shopping))
    for error_type in _ERROR_CODES:
        app.add_exception_handler(error_type, shopping_error)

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
