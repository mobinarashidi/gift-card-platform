from fastapi import FastAPI, Response, status

from application.application import Application


def create_http_app(application: Application) -> FastAPI:
    app = FastAPI(title="Gift Card Platform")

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
