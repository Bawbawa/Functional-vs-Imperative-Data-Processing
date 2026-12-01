"""
Pure functions for missing-value analysis and transformation.

This module is the functional core: functions do not prompt, print, or mutate
an input DataFrame. Each transformation returns a new DataFrame.
"""

from functools import reduce
from typing import Mapping

import pandas as pd


NUMERICAL = "numerical"
CATEGORICAL = "categorical"
DATA_TYPES = (NUMERICAL, CATEGORICAL)


_NUMERICAL_STRATEGIES = frozenset(
    {"mean", "median", "mode", "zero", "custom"}
)

_CATEGORICAL_STRATEGIES = frozenset(
    {"mode", "unknown", "custom"}
)

_REMOVAL_ACTIONS = {
    "remove_rows": lambda frame: frame.dropna(axis=0),
    "remove_columns": lambda frame: frame.dropna(axis=1),
    "remove_empty_columns": lambda frame: frame.dropna(
        axis=1, how="all"
    ),
}


# ============================================================
# 1. MISSING VALUE ANALYSIS
# ============================================================

def analyze_missing_values(dataset: pd.DataFrame) -> dict:
    """Return missing-value counts and percentages without changing dataset."""

    counts = dataset.isna().sum()

    percentages = (
        counts.div(len(dataset)).mul(100)
        if len(dataset)
        else counts.astype(float)
    )

    return {
        "total_missing": int(counts.sum()),
        "missing_per_column": counts.to_dict(),
        "missing_percentage": percentages.to_dict(),
    }


# ============================================================
# 2. COLUMN CLASSIFICATION
# ============================================================

def classify_column_type(series: pd.Series) -> str:
    """Classify booleans and non-numeric values as categorical."""

    return (
        NUMERICAL
        if pd.api.types.is_numeric_dtype(series.dtype)
        and not pd.api.types.is_bool_dtype(series.dtype)
        else CATEGORICAL
    )


def get_missing_columns_by_type(dataset: pd.DataFrame) -> dict:
    """Return affected columns grouped by data type using filter/map."""

    affected = filter(
        lambda name: dataset[name].isna().any(),
        dataset.columns
    )

    classified = map(
        lambda name: (
            classify_column_type(dataset[name]),
            name
        ),
        affected
    )

    return reduce(
        lambda result, item: {
            **result,
            item[0]: (*result[item[0]], item[1]),
        },
        classified,
        {
            NUMERICAL: (),
            CATEGORICAL: (),
        },
    )


# ============================================================
# 3. CONFIGURATION BUILDING
# ============================================================

def build_column_configuration(
    column: str,
    data_type: str,
    strategy_info: Mapping,
) -> dict:
    """
    Build the configuration for one column.

    This function only constructs configuration.
    It does not modify or process a DataFrame.
    """

    return {
        column: {
            "data_type": data_type,
            "strategy": strategy_info["strategy"],
            "custom_value": strategy_info.get("custom_value"),
        }
    }


def build_global_configuration(
    missing_columns_by_type: Mapping[str, tuple | list],
    strategies_by_type: Mapping[str, Mapping],
) -> dict:
    """Expand one selected strategy per data type into per-column settings."""

    entries = (
        (column, data_type, strategies_by_type[data_type])
        for data_type in DATA_TYPES
        for column in missing_columns_by_type.get(data_type, ())
    )

    return reduce(
        lambda config, entry: {
            **config,
            **build_column_configuration(*entry),
        },
        entries,
        {},
    )


def build_column_configurations(
    column_strategies: Mapping,
) -> dict:
    """
    Build configurations for individually configured columns.

    Uses the same configuration builder as global configuration.
    """

    return reduce(
        lambda config, entry: {
            **config,
            **build_column_configuration(
                entry[0],
                entry[1]["data_type"],
                entry[1],
            ),
        },
        column_strategies.items(),
        {},
    )


# ============================================================
# 4. CONFIGURATION VALIDATION
# ============================================================

def validate_configuration(
    dataset: pd.DataFrame,
    configuration: Mapping
) -> None:
    """Validate a complete batch configuration before any transformation."""

    missing_columns = get_missing_columns_by_type(dataset)

    expected_columns = frozenset(
        (*missing_columns[NUMERICAL], *missing_columns[CATEGORICAL])
    )

    configured_columns = frozenset(configuration)

    if configured_columns != expected_columns:

        missing = sorted(expected_columns - configured_columns)
        unexpected = sorted(configured_columns - expected_columns)

        raise ValueError(
            "Configuration must cover exactly the columns "
            "containing missing values. "
            f"Missing configurations: {missing}; "
            f"unexpected columns: {unexpected}."
        )

    def validate_item(item):

        column, settings = item

        actual_type = classify_column_type(dataset[column])

        declared_type = settings.get("data_type", actual_type)

        strategy = settings.get("strategy")

        allowed = (
            _NUMERICAL_STRATEGIES
            if actual_type == NUMERICAL
            else _CATEGORICAL_STRATEGIES
        )

        if declared_type != actual_type:
            raise ValueError(
                f"Incorrect data type declared for column '{column}'."
            )

        if strategy not in allowed:
            raise ValueError(
                f"Strategy '{strategy}' is not supported for "
                f"{actual_type} column '{column}'."
            )

        if strategy == "custom" and settings.get("custom_value") is None:
            raise ValueError(
                f"A custom value must be provided for column '{column}'."
            )

        if actual_type == NUMERICAL and strategy == "custom":

            try:
                float(settings["custom_value"])

            except (TypeError, ValueError) as error:
                raise ValueError(
                    f"Custom value for numerical column "
                    f"'{column}' must be numeric."
                ) from error

        return True

    tuple(map(validate_item, configuration.items()))


# ============================================================
# 5. FILL VALUE CALCULATION
# ============================================================

def _mode_value(series: pd.Series, column: str):
    """Return the most frequent non-missing value."""

    modes = series.mode(dropna=True)

    if modes.empty:
        raise ValueError(
            f"Cannot calculate mode for entirely empty column "
            f"'{column}'. Choose a custom value instead."
        )

    return modes.iloc[0]


def _fill_value(
    series: pd.Series,
    column: str,
    strategy: str,
    custom_value
):
    """Calculate a scalar fill value without side effects."""

    if strategy in {"mean", "median"} and series.dropna().empty:
        raise ValueError(
            f"Cannot calculate {strategy} for entirely empty "
            f"column '{column}'."
        )

    if strategy == "mean":
        value = series.mean()

    elif strategy == "median":
        value = series.median()

    elif strategy == "mode":
        value = _mode_value(series, column)

    elif strategy == "zero":
        value = 0

    elif strategy == "unknown":
        value = "Unknown"

    elif strategy == "custom":
        value = custom_value

    else:
        raise ValueError(
            f"Unsupported filling strategy: {strategy}"
        )

    if pd.isna(value):
        raise ValueError(
            f"Could not calculate a valid fill value "
            f"for column '{column}'."
        )

    return value


# ============================================================
# 6. COLUMN FILLING
# ============================================================

def fill_column(
    dataset: pd.DataFrame,
    column: str,
    strategy: str,
    custom_value=None
) -> pd.DataFrame:
    """Return a new frame with one column filled; input remains untouched."""

    if column not in dataset.columns:
        raise ValueError(
            f"Column '{column}' does not exist."
        )

    series = dataset[column]

    if not series.isna().any():
        return dataset.copy(deep=True)

    data_type = classify_column_type(series)

    allowed = (
        _NUMERICAL_STRATEGIES
        if data_type == NUMERICAL
        else _CATEGORICAL_STRATEGIES
    )

    if strategy not in allowed:
        raise ValueError(
            f"Strategy '{strategy}' is not supported for "
            f"{data_type} column '{column}'."
        )

    if strategy == "custom" and custom_value is None:
        raise ValueError(
            f"A custom value must be provided for column '{column}'."
        )

    if data_type == NUMERICAL and strategy == "custom":

        try:
            custom_value = float(custom_value)

        except (TypeError, ValueError) as error:
            raise ValueError(
                f"Custom value for numerical column "
                f"'{column}' must be numeric."
            ) from error

    value = _fill_value(
        series,
        column,
        strategy,
        custom_value
    )

    # Text replacement in Boolean/datetime/categorical extension
    # columns needs object dtype. Numeric strategies retain their
    # numeric dtype where possible.

    replacement = (
        series.astype("object")
        if data_type == CATEGORICAL
        and strategy in {"unknown", "custom"}
        else series
    )

    filled = replacement.fillna(value)

    # DataFrame.assign(**{column: ...}) only accepts string keywords, so it
    # fails for integer or other non-string labels (e.g. from
    # pd.read_csv(header=None)). Assigning on a private copy keeps the
    # function non-mutating for callers and works for any hashable label.
    result = dataset.copy(deep=True)
    result[column] = filled

    return result


# ============================================================
# 7. BATCH COLUMN STRATEGY EXECUTION
# ============================================================

def apply_column_strategies(
    dataset: pd.DataFrame,
    column_strategies: Mapping
) -> pd.DataFrame:
    """Apply a validated batch immutably through a left-to-right reduction."""

    validate_configuration(dataset, column_strategies)

    return reduce(
        lambda current, item: fill_column(
            current,
            item[0],
            item[1]["strategy"],
            item[1].get("custom_value"),
        ),
        column_strategies.items(),
        dataset.copy(deep=True),
    )


# ============================================================
# 8. GLOBAL CONFIGURATION EXECUTION
# ============================================================

def apply_global_configuration(
    dataset: pd.DataFrame,
    strategies_by_type: Mapping
) -> pd.DataFrame:
    """
    Build a per-column configuration from global choices,
    then reuse the common batch execution function.
    """

    missing_columns = get_missing_columns_by_type(dataset)

    configuration = build_global_configuration(
        missing_columns,
        strategies_by_type
    )

    return apply_column_strategies(
        dataset,
        configuration
    )


# ============================================================
# 9. GLOBAL ROW/COLUMN REMOVAL
# ============================================================

def apply_global_action(
    dataset: pd.DataFrame,
    action: str
) -> pd.DataFrame:
    """Apply one row/column-removal transformation immutably."""

    if action not in _REMOVAL_ACTIONS:
        raise ValueError(
            f"Unsupported global action: {action}"
        )

    return _REMOVAL_ACTIONS[action](dataset).copy(deep=True)