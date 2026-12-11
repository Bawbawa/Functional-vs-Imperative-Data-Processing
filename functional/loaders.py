import sqlite3
from pathlib import Path

import pandas as pd


def get_sqlite_tables(database_path):
    connection = sqlite3.connect(Path(database_path).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        cursor = connection.cursor()

        cursor.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
            AND name NOT LIKE 'sqlite_%'
            ORDER BY name;
        """)

        tables = cursor.fetchall()

        return [table[0] for table in tables]
    finally:
        connection.close()


def load_dataset(dataset_path, file_format, table_name=None):
    if file_format == "csv":
        return pd.read_csv(dataset_path)
    elif file_format == "json":
        return pd.read_json(dataset_path)
    elif file_format == "sqlite":
        if table_name is None:
            raise ValueError("A table name is required for SQLite.")

        connection = sqlite3.connect(Path(dataset_path).resolve().as_uri() + "?mode=ro", uri=True)

        try:
            query = f'SELECT * FROM "{table_name.replace(chr(34), chr(34) * 2)}"'
            return pd.read_sql_query(query, connection)

        finally:
            connection.close()
    else:
        raise ValueError("Unsupported dataset format.")
