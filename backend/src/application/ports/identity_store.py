from typing import Optional, Protocol

from domain.identity import UserAccount
from domain.wallet import WalletAccount


class UsernameAlreadyRegistered(ValueError):
    pass


class IdentityStoreUnavailable(RuntimeError):
    pass


class IdentityStore(Protocol):
    def add_user(
        self, user: UserAccount, password_hash: str, *, welcome_wallet: WalletAccount
    ) -> None: ...

    def get_credentials(
        self, username: str
    ) -> Optional[tuple[UserAccount, str]]: ...

    def add_session(
        self, user_id: str, token_digest: str, expires_at: int
    ) -> None: ...

    def get_session_user(
        self, token_digest: str, now: int
    ) -> Optional[UserAccount]: ...


class PasswordHasher(Protocol):
    def hash_password(self, password: str) -> str: ...

    def verify(self, password: str, password_hash: Optional[str]) -> bool: ...
