import re

import pandas as pd

from common.validation import parse_date


def standardize_column_names(df):
    """
    Standardize DataFrame column names.
    - Remove leading and trailing whitespace.
    - Convert names to lowercase.
    - Replace spaces with underscores.
    Modifies the DataFrame directly.
    """
    standardized_columns = []
    for column in df.columns:
        new_column = str(column).strip().lower().replace(" ", "_")

        standardized_columns.append(new_column)
    if len(set(standardized_columns)) != len(standardized_columns):
        raise ValueError("Duplicate column names after standardization.")
    df.columns = standardized_columns
    return df


def infer_column_types(df):
    """
    Infer the appropriate data type for each column.
    Returns a DataFrame with inferred types.
    """
    df = df.convert_dtypes()
    return df


def standardize_data_types(df):
    return infer_column_types(df)


def standardize_dates(df):
    """
    Detect columns with date-related names and convert them
    into datetime format.
    """
    date_keywords = ("date", "time", "timestamp")
    for column in df.columns:
        if any(keyword in re.split(r"[_\s]+", column.lower()) for keyword in date_keywords):
            df[column] = pd.to_datetime(df[column].map(parse_date))
    return df


def standardize_numeric_precision(df, precision=2):
    """
    Round floating-point columns to the specified precision.
    """
    numeric_columns = df.select_dtypes(include="floating").columns
    for column in numeric_columns:
        df[column] = df[column].round(precision)
    return df


def standardize_text_values(df):
    """
    Standardize text values by removing surrounding whitespace
    and converting them to lowercase.
    """
    text_columns = df.select_dtypes(include=["object", "string"]).columns
    for column in text_columns:
        df[column] = df[column].map(
            lambda value: value.strip().lower() if isinstance(value, str) else value
        )
    return df


def standardize_dataset(df):
    """
    Apply all standardization operations sequentially.
    while preserving the original dataFrame"""
    df = df.copy(deep=True)
    df = standardize_column_names(df)
    df = standardize_data_types(df)
    df = standardize_dates(df)
    df = standardize_numeric_precision(df)
    df = standardize_text_values(df)
    return df
