from hashlib import sha256
from secrets import token_urlsafe
from time import time
from uuid import uuid4

from application.ports.identity_store import IdentityStore, PasswordHasher
from domain.identity import UserAccount, normalize_username
from domain.wallet import WELCOME_CREDIT, WalletAccount


class InvalidCredentials(ValueError):
    pass


class AuthenticationRequired(ValueError):
    pass


class InvalidPassword(ValueError):
    pass


SESSION_LIFETIME = 24 * 60 * 60


class Identity:
    def __init__(self, store: IdentityStore, passwords: PasswordHasher) -> None:
        self._store = store
        self._passwords = passwords

    def register(self, username: str, password: str) -> UserAccount:
        if not 15 <= len(password) <= 128:
            raise InvalidPassword("Password must contain 15 to 128 characters.")
        user = UserAccount.register(str(uuid4()), username)
        self._store.add_user(
            user, self._passwords.hash_password(password),
            welcome_wallet=WalletAccount(user.id, WELCOME_CREDIT),
        )
        return user

    def login(self, username: str, password: str) -> str:
        if not 0 < len(password) <= 128:
            raise InvalidCredentials("Invalid username or password.")
        credentials = self._store.get_credentials(normalize_username(username))
        password_hash = credentials[1] if credentials is not None else None
        if not self._passwords.verify(password, password_hash) or credentials is None:
            raise InvalidCredentials("Invalid username or password.")

        user, _ = credentials
        token = token_urlsafe(32)
        self._store.add_session(
            user.id, sha256(token.encode()).hexdigest(),
            int(time()) + SESSION_LIFETIME,
        )
        return token

    def authenticate(self, token: str) -> UserAccount:
        if len(token) != 43:
            raise AuthenticationRequired("A valid bearer token is required.")
        user = self._store.get_session_user(
            sha256(token.encode()).hexdigest(), int(time())
        )
        if user is None:
            raise AuthenticationRequired("A valid bearer token is required.")
        return user
