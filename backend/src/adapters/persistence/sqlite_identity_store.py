import sqlite3
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Iterator, Optional

from adapters.persistence.sqlite_wallet import save_wallet
from application.ports.identity_store import (
    UsernameAlreadyRegistered,
    IdentityStoreUnavailable,
)
from domain.identity import UserAccount
from domain.wallet import WalletAccount


_SCHEMA = """
CREATE TABLE IF NOT EXISTS user_accounts (
    id TEXT PRIMARY KEY,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS user_sessions (
    token_digest TEXT PRIMARY KEY,
    user_id TEXT NOT NULL REFERENCES user_accounts(id),
    expires_at INTEGER NOT NULL
);
"""


class SQLiteIdentityStore:
    def __init__(self, path: Path) -> None:
        self._path = path

    @contextmanager
    def _connection(self) -> Iterator[sqlite3.Connection]:
        try:
            with closing(sqlite3.connect(self._path)) as connection, connection:
                connection.execute("PRAGMA foreign_keys = ON")
                yield connection
        except sqlite3.Error as error:
            raise IdentityStoreUnavailable("Identity storage is unavailable.") from error

    def initialize(self) -> None:
        with self._connection() as connection:
            connection.executescript(_SCHEMA)
            connection.execute("BEGIN IMMEDIATE")
            columns = connection.execute("PRAGMA table_info(user_accounts)")
            if any(column[1] == "email" for column in columns.fetchall()):
                # Keep existing account identifiers valid across the rename.
                connection.execute(
                    "ALTER TABLE user_accounts RENAME COLUMN email TO username"
                )

    def add_user(
        self, user: UserAccount, password_hash: str, *, welcome_wallet: WalletAccount
    ) -> None:
        with self._connection() as connection:
            result = connection.execute(
                """INSERT INTO user_accounts (id, username, password_hash)
                   VALUES (?, ?, ?) ON CONFLICT (username) DO NOTHING""",
                (user.id, user.username, password_hash),
            )
            if result.rowcount == 0:
                raise UsernameAlreadyRegistered("Username is already registered.")
            save_wallet(connection, welcome_wallet)

    def get_credentials(self, username: str) -> Optional[tuple[UserAccount, str]]:
        with self._connection() as connection:
            row = connection.execute(
                """SELECT id, username, password_hash
                   FROM user_accounts WHERE username = ?""",
                (username,),
            ).fetchone()
        if row is None:
            return None
        user_id, stored_username, password_hash = row
        return UserAccount(user_id, stored_username), password_hash

    def add_session(
        self, user_id: str, token_digest: str, expires_at: int
    ) -> None:
        with self._connection() as connection:
            connection.execute(
                """INSERT INTO user_sessions (token_digest, user_id, expires_at)
                   VALUES (?, ?, ?)""",
                (token_digest, user_id, expires_at),
            )

    def get_session_user(
        self, token_digest: str, now: int
    ) -> Optional[UserAccount]:
        with self._connection() as connection:
            row = connection.execute(
                """SELECT users.id, users.username
                   FROM user_sessions AS sessions
                   JOIN user_accounts AS users ON users.id = sessions.user_id
                   WHERE sessions.token_digest = ? AND sessions.expires_at > ?""",
                (token_digest, now),
            ).fetchone()
        return UserAccount(*row) if row is not None else None
