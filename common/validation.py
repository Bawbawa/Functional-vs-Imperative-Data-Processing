"""Small, side-effect-free validation helpers shared by both versions."""

import math

import pandas as pd


def numeric_values(dataset, column):
    if column not in dataset:
        raise ValueError(f"Unknown column: {column}")
    series = dataset[column]
    if not pd.api.types.is_numeric_dtype(series) or pd.api.types.is_bool_dtype(series):
        raise ValueError(f"Expected a numeric column: {column}")
    return tuple(float(value) for value in series.dropna() if math.isfinite(value))


def numeric_pairs(dataset, left, right):
    numeric_values(dataset, left)
    numeric_values(dataset, right)
    return tuple(
        (float(x), float(y))
        for x, y in zip(dataset[left], dataset[right])
        if pd.notna(x) and pd.notna(y) and math.isfinite(x) and math.isfinite(y)
    )


def trend_rows(dataset, date, column, frequency):
    numeric_values(dataset, column)
    if date not in dataset or not pd.api.types.is_datetime64_any_dtype(dataset[date]):
        raise ValueError(f"Expected a standardized date column: {date}")
    if frequency not in ("D", "M", "Y"):
        raise ValueError("Trend frequency must be D, M, or Y.")
    return tuple(
        (str(day.to_period(frequency)), float(value))
        for day, value in zip(dataset[date], dataset[column])
        if pd.notna(day) and pd.notna(value) and math.isfinite(value)
    )


def parse_date(value):
    """Preserve year-first ISO dates; interpret ambiguous dates day-first."""
    import re

    year_first = isinstance(value, str) and re.match(r"^\s*\d{4}[-/]", value)
    return pd.to_datetime(value, dayfirst=not bool(year_first), errors="coerce")
