"""The same storage contract applies to every repository implementation."""

import sqlite3

import pandas as pd
import pytest

from application.ports import StorageError
from infrastructure.repositories import CsvRepository, JsonRepository, SQLiteRepository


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
    assert normal.list_tables() == ['odd"; DROP TABLE sales; --', "sales"]


def test_sqlite_excludes_internal_tables_and_replaces_only_target(tmp_path):
    path = tmp_path / "data.db"
    with sqlite3.connect(path) as connection:
        connection.execute("CREATE TABLE keep (id INTEGER PRIMARY KEY AUTOINCREMENT)")
    repo = SQLiteRepository(path, "sales")
    repo.write(pd.DataFrame({"value": [1, 2]}))
    repo.write(pd.DataFrame({"value": [3]}))
    assert repo.list_tables() == ["keep", "sales"]
    assert repo.read()["value"].tolist() == [3]


def test_sqlite_requires_table_before_opening_database(tmp_path):
    repo = SQLiteRepository(tmp_path / "absent.db")
    with pytest.raises(ValueError, match="table"):
        repo.write(pd.DataFrame({"x": [1]}))
    assert not repo.path.exists()


def test_sqlite_reports_missing_table_and_invalid_database(tmp_path):
    path = tmp_path / "data.db"
    SQLiteRepository(path, "sales").write(pd.DataFrame({"value": [1]}))
    with pytest.raises(StorageError):
        SQLiteRepository(path, "absent").read()
    path.write_text("not a database")
    with pytest.raises(StorageError):
        SQLiteRepository(path).list_tables()
