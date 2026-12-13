from typing import Protocol

from domain.loyalty import LoyaltyAccount


class LoyaltyStoreUnavailable(RuntimeError):
    pass


class LoyaltyStore(Protocol):
    def get_account(self, user_id: str) -> LoyaltyAccount: ...
