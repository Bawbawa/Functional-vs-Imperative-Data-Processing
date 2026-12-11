"""The only production module that knows SQL, SQLite, or connection lifecycle."""

import sqlite3
from contextlib import closing
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

from application.ports import InvalidStorageTargetError, StorageError

_TABLES_QUERY = """
    SELECT name FROM sqlite_master
    WHERE type = 'table' AND substr(name, 1, 7) != 'sqlite_'
    ORDER BY name
"""


def _connect_read_only(path: Path) -> sqlite3.Connection:
    return sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)


def _quote_table_identifier(table: str | None) -> str:
    if not table or not table.strip() or "\x00" in table:
        raise InvalidStorageTargetError(
            "A non-empty SQLite table name without NUL characters is required."
        )
    # SQL parameters cannot bind identifiers; quote the complete identifier.
    return '"' + table.replace('"', '""') + '"'


@dataclass(frozen=True)
class SQLiteTableCatalog:
    """Dedicated database-level table catalog adapter (ISP/SRP)."""

    path: Path

    def list_tables(self) -> list[str]:
        try:
            with closing(_connect_read_only(self.path)) as connection:
                return [row[0] for row in connection.execute(_TABLES_QUERY).fetchall()]
        except sqlite3.Error as error:
            raise StorageError(f"Cannot list tables in {self.path}: {error}") from error


@dataclass(frozen=True)
class SQLiteRepository:
    """Table-level dataset persistence adapter."""

    path: Path
    table: str | None = None

    def list_tables(self) -> list[str]:
        return SQLiteTableCatalog(self.path).list_tables()

    def read(self) -> pd.DataFrame:
        identifier = _quote_table_identifier(self.table)
        try:
            with closing(_connect_read_only(self.path)) as connection:
                return pd.read_sql_query(f"SELECT * FROM {identifier}", connection)
        except (sqlite3.Error, pd.errors.DatabaseError) as error:
            raise StorageError(
                f"Cannot read table {self.table!r} in {self.path}: {error}"
            ) from error

    def write(self, dataset: pd.DataFrame) -> Path:
        _quote_table_identifier(self.table)
        try:
            # sqlite3's transaction context does not close the connection.
            with closing(sqlite3.connect(self.path)) as connection, connection:
                dataset.to_sql(self.table, connection, if_exists="replace", index=False)
        except (sqlite3.Error, pd.errors.DatabaseError, ValueError) as error:
            raise StorageError(
                f"Cannot write table {self.table!r} in {self.path}: {error}"
            ) from error
        return self.path
