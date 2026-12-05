"""
Pure functions for data transformation: filtering, computed columns and
aggregation.

This module is part of the functional core: no function prompts, prints or
mutates its input. Every transformation returns a new DataFrame, and the
whole stage is expressed as composition over an immutable specification:

    (dataset, spec) -> (transformed_dataset, aggregated_dataset | None)
"""

import operator
from functools import reduce
from typing import Mapping, Sequence

import pandas as pd


COMPARISON_OPERATORS = {
    ">": operator.gt,
    ">=": operator.ge,
    "<": operator.lt,
    "<=": operator.le,
    "==": operator.eq,
    "!=": operator.ne,
}

ARITHMETIC_OPERATORS = {
    "+": operator.add,
    "-": operator.sub,
    "*": operator.mul,
    "/": operator.truediv,
}

AGGREGATIONS = ("sum", "mean", "count", "min", "max")


# ============================================================
# 1. HELPERS
# ============================================================

def is_numeric_column(series: pd.Series) -> bool:
    """Return True for numeric, non-boolean columns."""

    return (
        pd.api.types.is_numeric_dtype(series.dtype)
        and not pd.api.types.is_bool_dtype(series.dtype)
    )


def _require_columns(dataset: pd.DataFrame, columns: Sequence) -> None:
    missing = tuple(
        column for column in columns
        if column is not None and column not in dataset.columns
    )

    if missing:
        raise ValueError(f"Unknown column(s): {list(missing)}")


def parse_condition_value(series: pd.Series, raw_value):
    """
    Convert a raw (usually typed-in) value to the type of the column it is
    compared against: float for numeric columns, Timestamp for dates and
    text otherwise. Raises ValueError when the value does not fit.
    """

    if is_numeric_column(series):
        return float(raw_value)

    if pd.api.types.is_datetime64_any_dtype(series.dtype):
        parsed = pd.to_datetime(raw_value, dayfirst=True, errors="coerce")

        if pd.isna(parsed):
            raise ValueError(f"'{raw_value}' is not a valid date.")

        return parsed

    return str(raw_value)


# ============================================================
# 2. FILTER ROWS
# ============================================================

def condition_mask(dataset: pd.DataFrame, condition: Mapping) -> pd.Series:
    """Return a boolean mask for one condition; missing values never match."""

    column = condition["column"]
    symbol = condition["operator"]

    _require_columns(dataset, (column,))

    if symbol not in COMPARISON_OPERATORS:
        raise ValueError(f"Unsupported comparison operator: {symbol}")

    series = dataset[column]
    compare = COMPARISON_OPERATORS[symbol]

    return (
        compare(series, condition["value"])
        .fillna(False)
        .astype(bool)
        & series.notna()
    )


def filter_rows(
    dataset: pd.DataFrame,
    conditions: Sequence[Mapping],
) -> pd.DataFrame:
    """
    Keep the rows matching every condition (logical AND).

    Each condition is {"column", "operator", "value"}, e.g.
    {"column": "sales", "operator": ">", "value": 1000}.
    The original index is preserved so removed rows can be reported.
    """

    mask = reduce(
        operator.and_,
        map(lambda condition: condition_mask(dataset, condition), conditions),
        pd.Series(True, index=dataset.index),
    )

    return dataset.loc[mask]


# ============================================================
# 3. COMPUTE NEW COLUMNS
# ============================================================

def add_arithmetic_column(
    dataset: pd.DataFrame,
    name: str,
    left: str,
    symbol: str,
    right,
) -> pd.DataFrame:
    """
    Add `name = left <symbol> right`.

    `left` is a column; `right` is a column name or a numeric constant.
    """

    if symbol not in ARITHMETIC_OPERATORS:
        raise ValueError(f"Unsupported arithmetic operator: {symbol}")

    right_is_column = isinstance(right, str)

    _require_columns(dataset, (left, right if right_is_column else None))

    right_operand = dataset[right] if right_is_column else right

    return dataset.assign(**{
        name: ARITHMETIC_OPERATORS[symbol](dataset[left], right_operand)
    })


def add_growth_column(
    dataset: pd.DataFrame,
    name: str,
    column: str,
    order_by: str | None = None,
    group_by: str | None = None,
) -> pd.DataFrame:
    """
    Add the percentage growth of `column` relative to the previous row,
    e.g. Sales Growth = (sales / previous sales - 1) * 100.

    Rows are compared in `order_by` order (stable; current order when None)
    and, when `group_by` is given, only against rows of the same group.
    The first row of each group has no growth (missing). Row order of the
    returned DataFrame is unchanged.
    """

    _require_columns(dataset, (column, order_by, group_by))

    if not is_numeric_column(dataset[column]):
        raise ValueError(f"Growth requires a numeric column: '{column}'")

    # Work on row positions so duplicate index labels are safe.
    positional = dataset.reset_index(drop=True)

    ordered = (
        positional.sort_values(order_by, kind="stable")
        if order_by
        else positional
    )

    values = ordered[column].astype("float64")

    previous = (
        values.groupby(ordered[group_by], sort=False).shift(1)
        if group_by
        else values.shift(1)
    )

    growth = values.div(previous).sub(1).mul(100).round(2)

    return dataset.assign(**{name: growth.sort_index().to_numpy()})


_COLUMN_BUILDERS = {
    "arithmetic": lambda frame, spec: add_arithmetic_column(
        frame, spec["name"], spec["left"], spec["operator"], spec["right"]
    ),
    "growth": lambda frame, spec: add_growth_column(
        frame,
        spec["name"],
        spec["column"],
        spec.get("order_by"),
        spec.get("group_by"),
    ),
}


def compute_columns(
    dataset: pd.DataFrame,
    column_specs: Sequence[Mapping],
) -> pd.DataFrame:
    """Apply each computed-column specification in order."""

    def apply_spec(frame, spec):
        if spec["type"] not in _COLUMN_BUILDERS:
            raise ValueError(f"Unknown computed column type: {spec['type']}")

        return _COLUMN_BUILDERS[spec["type"]](frame, spec)

    return reduce(apply_spec, column_specs, dataset)


# ============================================================
# 4. AGGREGATE BY KEY
# ============================================================

def aggregate_column_name(column: str, function: str) -> str:
    return f"{function}_{column}"


def aggregate(
    dataset: pd.DataFrame,
    group_by: str,
    column: str,
    function: str,
) -> pd.DataFrame:
    """
    Aggregate `column` per value of `group_by`, e.g. total sales per region.

    Missing values are ignored; rows with a missing key are dropped.
    Returns a DataFrame with columns [group_by, "<function>_<column>"],
    sorted by key.
    """

    _require_columns(dataset, (group_by, column))

    if function not in AGGREGATIONS:
        raise ValueError(f"Unsupported aggregation: {function}")

    if function != "count" and not is_numeric_column(dataset[column]):
        raise ValueError(
            f"'{function}' requires a numeric column: '{column}'"
        )

    return (
        dataset
        .groupby(group_by, sort=True, dropna=True)[column]
        .agg(function)
        .reset_index(name=aggregate_column_name(column, function))
    )


# ============================================================
# 5. FULL TRANSFORMATION STAGE
# ============================================================

def transform_dataset(dataset: pd.DataFrame, spec: Mapping) -> tuple:
    """
    Run filters, then computed columns, then the optional aggregation.

    spec = {
        "filters": [{"column", "operator", "value"}, ...],
        "computed_columns": [{"type": "arithmetic" | "growth", ...}, ...],
        "aggregation": {"group_by", "column", "function"} | None,
    }
    """

    transformed = (
        dataset
        .pipe(filter_rows, spec.get("filters", ()))
        .pipe(compute_columns, spec.get("computed_columns", ()))
    )

    aggregation = spec.get("aggregation")

    aggregated = (
        aggregate(
            transformed,
            aggregation["group_by"],
            aggregation["column"],
            aggregation["function"],
        )
        if aggregation
        else None
    )

    return transformed, aggregated
