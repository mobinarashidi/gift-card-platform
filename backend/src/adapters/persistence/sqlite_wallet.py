import sqlite3

from domain.wallet import WalletAccount


def save_wallet(connection: sqlite3.Connection, account: WalletAccount) -> None:
    connection.execute(
        """INSERT INTO wallet_accounts (user_id, balance) VALUES (?, ?)
           ON CONFLICT (user_id) DO UPDATE SET balance = excluded.balance""",
        (account.user_id, account.balance),
    )
