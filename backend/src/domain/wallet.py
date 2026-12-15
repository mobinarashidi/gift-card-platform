from dataclasses import dataclass, replace


WELCOME_CREDIT = 100_000


class InsufficientWalletFunds(ValueError):
    pass


@dataclass(frozen=True)
class WalletAccount:
    user_id: str
    balance: int = 0

    def credit(self, amount: int) -> "WalletAccount":
        self._ensure_positive_amount(amount)
        return replace(self, balance=self.balance + amount)

    def debit(self, amount: int) -> "WalletAccount":
        self._ensure_positive_amount(amount)
        if amount > self.balance:
            raise InsufficientWalletFunds("Not enough funds in your wallet.")
        return replace(self, balance=self.balance - amount)

    @staticmethod
    def _ensure_positive_amount(amount: int) -> None:
        if type(amount) is not int or amount <= 0:
            raise ValueError("A wallet amount must be a positive integer.")
