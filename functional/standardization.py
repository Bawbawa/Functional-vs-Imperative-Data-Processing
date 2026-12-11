import re

import pandas as pd

from common.validation import parse_date


def standardize_column_names(df):
    """
    Standardize DataFrame column names.
    - Remove leading and trailing whitespace.
    - Convert names to lowercase.
    - Replace spaces with underscores.
    Returns a new DataFrame without modifying the original.
    """
    result = df.rename(columns=lambda col: str(col).strip().lower().replace(" ", "_"))
    if result.columns.duplicated().any():
        raise ValueError("Duplicate column names after standardization.")
    return result


def infer_column_types(df):
    """
    Infer the appropriate data type for each column.
    Returns a new DataFrame with inferred types.
    """
    return df.convert_dtypes()


def standardize_data_types(df):
    return infer_column_types(df)


def standardize_text_values(df):
    """
    Standardize text values by removing surrounding whitespace
    and converting them to lowercase.
    """
    return df.assign(
        **{
            col: df[col].map(
                lambda value: value.strip().lower() if isinstance(value, str) else value
            )
            for col in df.select_dtypes(include=["object", "string"]).columns
        }
    )


def standardize_dates(df):
    """
    Detect columns with date-related names and convert them
    into datetime format.
    Supports mixed date formats and prioritizes day-first dates.
    """
    date_keywords = ("date", "time", "timestamp")
    return df.assign(
        **{
            col: pd.to_datetime(df[col].map(parse_date))
            for col in df.columns
            if any(keyword in re.split(r"[_\s]+", col.lower()) for keyword in date_keywords)
        }
    )


def standardize_numeric_precision(df, precision=2):
    return df.assign(
        **{col: df[col].round(precision) for col in df.select_dtypes(include="floating").columns}
    )


def standardize_dataset(df):
    return (
        df.pipe(standardize_column_names)
        .pipe(standardize_data_types)
        .pipe(standardize_dates)
        .pipe(standardize_numeric_precision)
        .pipe(standardize_text_values)
    )
