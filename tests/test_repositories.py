"""The same storage contract applies to every repository implementation."""

import sqlite3
from contextlib import closing

import pandas as pd
import pytest

from application.ports import InvalidStorageTargetError, StorageError
from bootstrap import create_table_catalog, find_table_catalog
from infrastructure.repositories import (
    CsvRepository,
    JsonRepository,
    SQLiteRepository,
    SQLiteTableCatalog,
)


@pytest.fixture(params=[CsvRepository, JsonRepository, SQLiteRepository])
def repository(request, tmp_path):
    path = tmp_path / "dataset"
    if request.param is SQLiteRepository:
        return request.param(path, table="sales")
    return request.param(path)


def test_repository_round_trip_preserves_input(repository):
    data = pd.DataFrame({"sales": [1.5, 2.5], "region": ["a", "b"]})
    original = data.copy(deep=True)
    assert repository.write(data) == repository.path
    pd.testing.assert_frame_equal(repository.read(), original)
    pd.testing.assert_frame_equal(data, original)


def test_missing_source_raises_storage_error_without_creating_file(repository):
    with pytest.raises(StorageError):
        repository.read()
    assert not repository.path.exists()


def test_sqlite_quotes_table_names_and_preserves_other_tables(tmp_path):
    path = tmp_path / "data.db"
    normal = SQLiteRepository(path, "sales")
    unusual = SQLiteRepository(path, 'odd"; DROP TABLE sales; --')
    normal.write(pd.DataFrame({"value": [1]}))
    unusual.write(pd.DataFrame({"value": [2]}))
    assert normal.read()["value"].tolist() == [1]
    assert unusual.read()["value"].tolist() == [2]
    assert SQLiteTableCatalog(path).list_tables() == ['odd"; DROP TABLE sales; --', "sales"]


def test_sqlite_excludes_internal_tables_and_replaces_only_target(tmp_path):
    path = tmp_path / "data.db"
    with closing(sqlite3.connect(path)) as connection, connection:
        connection.execute("CREATE TABLE keep (id INTEGER PRIMARY KEY AUTOINCREMENT)")
    repo = SQLiteRepository(path, "sales")
    repo.write(pd.DataFrame({"value": [1, 2]}))
    repo.write(pd.DataFrame({"value": [3]}))
    assert repo.list_tables() == ["keep", "sales"]
    assert repo.read()["value"].tolist() == [3]


def test_sqlite_requires_table_before_opening_database_and_honors_storage_error_lsp(tmp_path):
    repo = SQLiteRepository(tmp_path / "absent.db")
    with pytest.raises(InvalidStorageTargetError, match="table"):
        repo.write(pd.DataFrame({"x": [1]}))
    with pytest.raises(StorageError, match="table"):
        repo.read()
    with pytest.raises(ValueError, match="table"):
        repo.write(pd.DataFrame({"x": [1]}))
    assert not repo.path.exists()


def test_sqlite_reports_missing_table_and_invalid_database(tmp_path):
    path = tmp_path / "data.db"
    SQLiteRepository(path, "sales").write(pd.DataFrame({"value": [1]}))
    with pytest.raises(StorageError):
        SQLiteRepository(path, "absent").read()
    path.write_text("not a database", encoding="utf-8")
    with pytest.raises(StorageError):
        SQLiteTableCatalog(path).list_tables()


def test_catalog_segregation_between_single_and_multi_table_formats(tmp_path):
    db_path = tmp_path / "sales.db"
    SQLiteRepository(db_path, "orders").write(pd.DataFrame({"id": [1]}))
    assert find_table_catalog(tmp_path / "sales.csv") is None
    assert find_table_catalog(tmp_path / "sales.json") is None
    assert create_table_catalog(db_path).list_tables() == ["orders"]
    with pytest.raises(ValueError, match="not supported"):
        create_table_catalog(tmp_path / "sales.csv")
