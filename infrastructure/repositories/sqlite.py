"""The only production module that knows SQL, SQLite, or connection lifecycle."""

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from application.ports import StorageError

_TABLES_QUERY = """
    SELECT name FROM sqlite_master
    WHERE type = 'table' AND substr(name, 1, 7) != 'sqlite_'
    ORDER BY name
"""


@dataclass(frozen=True)
class SQLiteRepository:
    path: Path
    table: str | None = None

    def _table_identifier(self) -> str:
        if not self.table or "\x00" in self.table:
            raise ValueError("A non-empty SQLite table name without NUL characters is required.")
        # SQL parameters cannot bind identifiers; quote the complete identifier.
        return '"' + self.table.replace('"', '""') + '"'

    def _connect_read_only(self):
        return sqlite3.connect(self.path.resolve().as_uri() + "?mode=ro", uri=True)

    def list_tables(self) -> list[str]:
        try:
            with closing(self._connect_read_only()) as connection:
                return [row[0] for row in connection.execute(_TABLES_QUERY).fetchall()]
        except sqlite3.Error as error:
            raise StorageError(f"Cannot list tables in {self.path}: {error}") from error

    def read(self) -> pd.DataFrame:
        identifier = self._table_identifier()
        try:
            with closing(self._connect_read_only()) as connection:
                return pd.read_sql_query(f"SELECT * FROM {identifier}", connection)
        except (sqlite3.Error, pd.errors.DatabaseError) as error:
            raise StorageError(
                f"Cannot read table {self.table!r} in {self.path}: {error}"
            ) from error

    def write(self, dataset: pd.DataFrame) -> Path:
        self._table_identifier()
        try:
            # sqlite3's transaction context does not close the connection.
            with closing(sqlite3.connect(self.path)) as connection, connection:
                dataset.to_sql(self.table, connection, if_exists="replace", index=False)
        except (sqlite3.Error, pd.errors.DatabaseError, ValueError) as error:
            raise StorageError(
                f"Cannot write table {self.table!r} in {self.path}: {error}"
            ) from error
        return self.path
