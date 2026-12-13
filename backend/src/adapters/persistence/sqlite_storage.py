import sqlite3
from contextlib import closing
from pathlib import Path


class SQLiteStorage:
    def __init__(self, path: Path) -> None:
        self._path = path

    def is_available(self) -> bool:
        try:
            with closing(sqlite3.connect(self._path)) as connection:
                connection.execute("PRAGMA schema_version").fetchone()
        except sqlite3.Error:
            return False
        return True
