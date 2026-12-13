import sqlite3
from contextlib import closing
from pathlib import Path

from application.ports.loyalty_store import LoyaltyStoreUnavailable
from domain.loyalty import LoyaltyAccount


class SQLiteLoyaltyStore:
    def __init__(self, path: Path) -> None:
        self._path = path

    def initialize(self) -> None:
        with closing(sqlite3.connect(self._path)) as connection, connection:
            connection.execute(
                """CREATE TABLE IF NOT EXISTS loyalty_accounts (
                    user_id TEXT PRIMARY KEY REFERENCES user_accounts(id),
                    available_points INTEGER NOT NULL CHECK (available_points >= 0)
                )"""
            )

    def get_account(self, user_id: str) -> LoyaltyAccount:
        try:
            with closing(sqlite3.connect(self._path)) as connection:
                row = connection.execute(
                    "SELECT available_points FROM loyalty_accounts WHERE user_id = ?",
                    (user_id,),
                ).fetchone()
        except sqlite3.Error as error:
            raise LoyaltyStoreUnavailable("Loyalty storage is unavailable.") from error
        return LoyaltyAccount(user_id, row[0] if row is not None else 0)
