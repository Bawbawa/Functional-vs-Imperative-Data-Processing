"""Save processed datasets without modifying the original source files."""

import sqlite3
from pathlib import Path

import pandas as pd


def build_output_path(source_path, label="processed"):
    """Generate a unique output path next to the original file.

    `label` names the output, e.g. sales_processed.csv or
    sales_aggregated.csv.
    """
    source = Path(source_path)

    output_path = source.with_name(
        f"{source.stem}_{label}{source.suffix}"
    )

    counter = 2

    while output_path.exists():
        output_path = source.with_name(
            f"{source.stem}_{label}_{counter}{source.suffix}"
        )
        counter += 1

    return output_path


def save_dataset(dataset, output_path, file_format, table_name=None):
    """
    Save a processed DataFrame to a new file.

    Supported formats: CSV, JSON, SQLite.
    The original source file is never modified.
    """
    output_path = Path(output_path)

    if file_format == "csv":
        dataset.to_csv(output_path, index=False)

    elif file_format == "json":
        dataset.to_json(
            output_path,
            orient="columns",
            indent=4
        )

    elif file_format == "sqlite":
        if not table_name:
            raise ValueError(
                "A table name is required when saving a SQLite dataset."
            )

        with sqlite3.connect(output_path) as connection:
            dataset.to_sql(
                table_name,
                connection,
                if_exists="replace",
                index=False
            )

    else:
        raise ValueError(f"Unsupported output format: {file_format}")

    return output_path
