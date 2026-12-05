"""
Imperative implementation of data transformation: filtering, computed
columns and aggregation.

This module uses explicit loops, accumulator variables and direct DataFrame
modification. Column steps modify the supplied DataFrame in place; filtering
returns the kept rows. transform_dataset() copies its input once so the
caller's data is preserved.
"""

import math

import pandas as pd


COMPARISON_OPERATORS = (">", ">=", "<", "<=", "==", "!=")
ARITHMETIC_OPERATORS = ("+", "-", "*", "/")
AGGREGATIONS = ("sum", "mean", "count", "min", "max")


# ============================================================
# 1. HELPERS
# ============================================================

def is_numeric_column(series):
    """Return True for numeric, non-boolean columns."""

    if not pd.api.types.is_numeric_dtype(series.dtype):
        return False

    if pd.api.types.is_bool_dtype(series.dtype):
        return False

    return True


def _require_columns(dataset, columns):
    missing = []

    for column in columns:
        if column is not None and column not in dataset.columns:
            missing.append(column)

    if missing:
        raise ValueError(f"Unknown column(s): {missing}")


def parse_condition_value(series, raw_value):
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


def _compare(cell, symbol, value):
    """Compare one cell with a value using the given operator symbol."""

    if symbol == ">":
        return cell > value
    if symbol == ">=":
        return cell >= value
    if symbol == "<":
        return cell < value
    if symbol == "<=":
        return cell <= value
    if symbol == "==":
        return cell == value
    if symbol == "!=":
        return cell != value

    raise ValueError(f"Unsupported comparison operator: {symbol}")


# ============================================================
# 2. FILTER ROWS
# ============================================================

def filter_rows(dataset, conditions):
    """
    Keep the rows that pass every condition (logical AND).

    Each condition is {"column", "operator", "value"}, e.g.
    {"column": "sales", "operator": ">", "value": 1000}.
    Missing values never match. The original index is preserved.

    Rows are checked one by one in a loop. pandas no longer supports
    dropping rows in place, so the kept rows are returned as a new frame.
    """

    for condition in conditions:
        _require_columns(dataset, [condition["column"]])

        if condition["operator"] not in COMPARISON_OPERATORS:
            raise ValueError(
                f"Unsupported comparison operator: {condition['operator']}"
            )

    # Rows are addressed by position so duplicate index labels are safe.
    rows_to_keep = []

    for position in range(len(dataset)):
        keep_row = True

        for condition in conditions:
            column_position = dataset.columns.get_loc(condition["column"])
            cell = dataset.iat[position, column_position]

            if pd.isna(cell):
                keep_row = False
                break

            if not _compare(cell, condition["operator"], condition["value"]):
                keep_row = False
                break

        if keep_row:
            rows_to_keep.append(position)

    return dataset.iloc[rows_to_keep].copy()


# ============================================================
# 3. COMPUTE NEW COLUMNS
# ============================================================

def add_arithmetic_column(dataset, name, left, symbol, right):
    """
    Add, in place, `name = left <symbol> right`.

    `left` is a column; `right` is a column name or a numeric constant.
    """

    if symbol not in ARITHMETIC_OPERATORS:
        raise ValueError(f"Unsupported arithmetic operator: {symbol}")

    right_is_column = isinstance(right, str)

    if right_is_column:
        _require_columns(dataset, [left, right])
        right_operand = dataset[right]
    else:
        _require_columns(dataset, [left])
        right_operand = right

    if symbol == "+":
        dataset[name] = dataset[left] + right_operand
    elif symbol == "-":
        dataset[name] = dataset[left] - right_operand
    elif symbol == "*":
        dataset[name] = dataset[left] * right_operand
    else:
        dataset[name] = dataset[left] / right_operand

    return dataset


def _percent_change(current, previous):
    """Return (current / previous - 1) * 100 with float division semantics."""

    if math.isnan(current) or math.isnan(previous):
        return math.nan

    if previous == 0:
        if current == 0:
            return math.nan
        ratio = math.inf if current > 0 else -math.inf
    else:
        ratio = current / previous

    return (ratio - 1) * 100


def add_growth_column(dataset, name, column, order_by=None, group_by=None):
    """
    Add, in place, the percentage growth of `column` relative to the
    previous row, e.g. Sales Growth = (sales / previous sales - 1) * 100.

    Rows are visited in `order_by` order (stable; current order when None)
    and, when `group_by` is given, only compared with rows of the same
    group. The first row of each group has no growth (missing).
    """

    _require_columns(dataset, [column, order_by, group_by])

    if not is_numeric_column(dataset[column]):
        raise ValueError(f"Growth requires a numeric column: '{column}'")

    # Rows are addressed by position so duplicate index labels are safe.
    if order_by:
        visit_order = (
            dataset.reset_index(drop=True)
            .sort_values(order_by, kind="stable")
            .index
        )
    else:
        visit_order = range(len(dataset))

    value_position = dataset.columns.get_loc(column)
    group_position = None
    if group_by:
        group_position = dataset.columns.get_loc(group_by)

    previous_by_group = {}
    growth_by_position = [math.nan] * len(dataset)

    for position in visit_order:
        value = dataset.iat[position, value_position]

        if pd.isna(value):
            current = math.nan
        else:
            current = float(value)

        if group_by:
            key = dataset.iat[position, group_position]

            if pd.isna(key):
                continue
        else:
            key = None

        if key in previous_by_group:
            growth = _percent_change(current, previous_by_group[key])
        else:
            growth = math.nan

        growth_by_position[position] = growth
        previous_by_group[key] = current

    dataset[name] = pd.Series(
        growth_by_position, index=dataset.index, dtype="float64"
    ).round(2)

    return dataset


def compute_columns(dataset, column_specs):
    """Apply each computed-column specification in order, in place."""

    for spec in column_specs:
        if spec["type"] == "arithmetic":
            add_arithmetic_column(
                dataset,
                spec["name"],
                spec["left"],
                spec["operator"],
                spec["right"],
            )
        elif spec["type"] == "growth":
            add_growth_column(
                dataset,
                spec["name"],
                spec["column"],
                spec.get("order_by"),
                spec.get("group_by"),
            )
        else:
            raise ValueError(f"Unknown computed column type: {spec['type']}")

    return dataset


# ============================================================
# 4. AGGREGATE BY KEY
# ============================================================

def aggregate_column_name(column, function):
    return f"{function}_{column}"


def aggregate(dataset, group_by, column, function):
    """
    Aggregate `column` per value of `group_by`, e.g. total sales per region.

    Missing values are ignored; rows with a missing key are dropped.
    Returns a new DataFrame with columns [group_by, "<function>_<column>"],
    sorted by key.
    """

    _require_columns(dataset, [group_by, column])

    if function not in AGGREGATIONS:
        raise ValueError(f"Unsupported aggregation: {function}")

    if function != "count" and not is_numeric_column(dataset[column]):
        raise ValueError(
            f"'{function}' requires a numeric column: '{column}'"
        )

    totals = {}
    counts = {}
    minimums = {}
    maximums = {}

    key_position = dataset.columns.get_loc(group_by)
    value_position = dataset.columns.get_loc(column)

    for position in range(len(dataset)):
        key = dataset.iat[position, key_position]

        if pd.isna(key):
            continue

        if key not in counts:
            totals[key] = 0
            counts[key] = 0
            minimums[key] = None
            maximums[key] = None

        value = dataset.iat[position, value_position]

        if pd.isna(value):
            continue

        counts[key] += 1

        if function == "count":
            continue

        totals[key] += value

        if minimums[key] is None or value < minimums[key]:
            minimums[key] = value

        if maximums[key] is None or value > maximums[key]:
            maximums[key] = value

    keys = sorted(counts)
    results = []

    for key in keys:
        if function == "sum":
            results.append(totals[key])
        elif function == "count":
            results.append(counts[key])
        elif counts[key] == 0:
            results.append(math.nan)
        elif function == "mean":
            results.append(totals[key] / counts[key])
        elif function == "min":
            results.append(minimums[key])
        else:
            results.append(maximums[key])

    aggregated = pd.DataFrame({
        group_by: keys,
        aggregate_column_name(column, function): results,
    })

    return aggregated


# ============================================================
# 5. FULL TRANSFORMATION STAGE
# ============================================================

def transform_dataset(dataset, spec):
    """
    Run filters, then computed columns, then the optional aggregation,
    on a copy of the dataset.

    spec = {
        "filters": [{"column", "operator", "value"}, ...],
        "computed_columns": [{"type": "arithmetic" | "growth", ...}, ...],
        "aggregation": {"group_by", "column", "function"} | None,
    }
    """

    transformed = dataset.copy(deep=True)

    transformed = filter_rows(transformed, spec.get("filters", []))
    compute_columns(transformed, spec.get("computed_columns", []))

    aggregated = None
    aggregation = spec.get("aggregation")

    if aggregation:
        aggregated = aggregate(
            transformed,
            aggregation["group_by"],
            aggregation["column"],
            aggregation["function"],
        )

    return transformed, aggregated
