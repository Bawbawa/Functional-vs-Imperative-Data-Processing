"""Imperative dataset loaders for CSV, JSON, and SQLite sources."""

import sqlite3
from pathlib import Path

import pandas as pd


def get_sqlite_tables(database_path):
    """Return user-created table names from an SQLite database."""
    connection = sqlite3.connect(Path(database_path).resolve().as_uri() + "?mode=ro", uri=True)
    try:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
              AND name NOT LIKE 'sqlite_%'
            ORDER BY name;
            """
        )

        rows = cursor.fetchall()
        tables = []

        for row in rows:
            tables.append(row[0])

        return tables
    finally:
        connection.close()


def load_dataset(dataset_path, file_format, table_name=None):
    """Load a dataset and return it as a pandas DataFrame."""
    if file_format == "csv":
        dataset = pd.read_csv(dataset_path)
        return dataset
    if file_format == "json":
        dataset = pd.read_json(dataset_path)
        return dataset
    if file_format == "sqlite":
        if table_name is None:
            raise ValueError("A table name is required for SQLite.")

        connection = sqlite3.connect(Path(dataset_path).resolve().as_uri() + "?mode=ro", uri=True)

        try:
            # Escape embedded double quotes in the SQLite table identifier.
            safe_table_name = table_name.replace('"', '""')
            query = f'SELECT * FROM "{safe_table_name}"'
            dataset = pd.read_sql_query(query, connection)
            return dataset

        finally:
            connection.close()
    raise ValueError("Unsupported dataset format.")
