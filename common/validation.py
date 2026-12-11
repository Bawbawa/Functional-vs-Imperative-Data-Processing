"""Small, side-effect-free validation helpers shared by both versions."""

import math
import re
from collections.abc import Mapping, Sequence
from typing import Any

import pandas as pd

_YEAR_FIRST_DATE = re.compile(r"^\s*\d{4}[-/]")


def _is_non_string_sequence(value: Any) -> bool:
    return isinstance(value, Sequence) and not isinstance(value, (str, bytes))


def validate_pipeline_spec(spec: Any) -> None:
    """Validate pipeline specification structure upfront with readable ValueErrors."""
    if not isinstance(spec, Mapping):
        raise ValueError("Pipeline specification must be a mapping.")

    if "standardize" in spec and not isinstance(spec["standardize"], bool):
        raise ValueError("'standardize' must be a boolean.")

    missing = spec.get("missing")
    if missing is not None and not isinstance(missing, (str, Mapping)):
        raise ValueError("'missing' must be an action name or a column-strategy mapping.")
    if isinstance(missing, Mapping):
        for column, settings in missing.items():
            if not isinstance(settings, Mapping) or "strategy" not in settings:
                raise ValueError(
                    f"Missing-value configuration for '{column}' must be a mapping with 'strategy'."
                )

    filters = spec.get("filters", ())
    if not _is_non_string_sequence(filters):
        raise ValueError("'filters' must be a list or tuple of condition mappings.")
    for condition in filters:
        if not isinstance(condition, Mapping) or not {"column", "operator", "value"} <= set(
            condition
        ):
            raise ValueError(
                "Each filter condition must include 'column', 'operator', and 'value'."
            )

    computed = spec.get("computed_columns", ())
    if not _is_non_string_sequence(computed):
        raise ValueError("'computed_columns' must be a list or tuple of column specifications.")
    for item in computed:
        if not isinstance(item, Mapping) or not {"type", "name"} <= set(item):
            raise ValueError("Each computed column must include 'type' and 'name'.")
        kind = item["type"]
        if kind == "arithmetic" and not {"left", "operator", "right"} <= set(item):
            raise ValueError(
                f"Arithmetic column '{item['name']}' requires 'left', 'operator', and 'right'."
            )
        if kind == "growth" and "column" not in item:
            raise ValueError(f"Growth column '{item['name']}' requires 'column'.")

    aggregation = spec.get("aggregation")
    if aggregation is not None:
        if not isinstance(aggregation, Mapping) or not {"group_by", "column", "function"} <= set(
            aggregation
        ):
            raise ValueError("'aggregation' must include 'group_by', 'column', and 'function'.")

    analysis = spec.get("analysis")
    if analysis is not None:
        if not isinstance(analysis, Mapping):
            raise ValueError("'analysis' must be a mapping.")
        columns = analysis.get("columns", ())
        if not _is_non_string_sequence(columns) or not all(isinstance(c, str) for c in columns):
            raise ValueError("'analysis.columns' must be a sequence of column names.")
        pair = analysis.get("correlation")
        if pair is not None and (
            not _is_non_string_sequence(pair)
            or len(pair) != 2
            or not all(isinstance(c, str) for c in pair)
        ):
            raise ValueError("'analysis.correlation' must contain exactly two column names.")
        trend_spec = analysis.get("trend")
        if trend_spec is not None and (
            not isinstance(trend_spec, Mapping) or not {"date", "column"} <= set(trend_spec)
        ):
            raise ValueError("'analysis.trend' must include 'date' and 'column'.")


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
    year_first = isinstance(value, str) and _YEAR_FIRST_DATE.match(value)
    return pd.to_datetime(value, dayfirst=not bool(year_first), errors="coerce")
