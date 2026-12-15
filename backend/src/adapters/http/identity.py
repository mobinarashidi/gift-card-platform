from typing import Annotated, Optional

from fastapi import APIRouter, Body, Depends, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from application.usecases.identity import AuthenticationRequired, Identity
from domain.identity import UserAccount


_bearer = HTTPBearer(auto_error=False)


def create_current_user(identity: Identity):
    def current_user(
        credentials: Annotated[
            Optional[HTTPAuthorizationCredentials], Depends(_bearer)
        ],
    ) -> UserAccount:
        if credentials is None:
            raise AuthenticationRequired("A valid bearer token is required.")
        return identity.authenticate(credentials.credentials)

    return current_user


def create_identity_router(identity: Identity) -> APIRouter:
    router = APIRouter(prefix="/auth", tags=["auth"])

    @router.post("/register", status_code=status.HTTP_201_CREATED)
    def register(
        username: Annotated[str, Body(max_length=254)],
        password: Annotated[str, Body()],
    ) -> dict[str, str]:
        account = identity.register(username, password)
        return {"id": account.id, "username": account.username}

    @router.post("/login")
    def login(
        username: Annotated[str, Body(max_length=254)],
        password: Annotated[str, Body()],
    ) -> dict[str, str]:
        return {
            "access_token": identity.login(username, password),
            "token_type": "bearer",
        }

    return router
