from application.ports.shopping_store import TransactionStore, WalletSession
from domain.wallet import WalletAccount


DEMO_TOP_UP_AMOUNT = 100_000


class Wallet:
    def __init__(self, store: TransactionStore[WalletSession]) -> None:
        self._store = store

    def get_account(self, user_id: str) -> WalletAccount:
        with self._store.transaction() as session:
            return session.get_wallet(user_id)

    def top_up_demo(self, user_id: str, request_id: str) -> WalletAccount:
        with self._store.transaction(write=True) as session:
            account = session.get_wallet(user_id)
            if session.record_wallet_top_up(user_id, request_id):
                account = account.credit(DEMO_TOP_UP_AMOUNT)
                session.save_wallet(account)
            return account
