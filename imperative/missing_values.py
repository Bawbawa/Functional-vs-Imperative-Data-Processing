"""
Imperative implementation of missing-value analysis and transformation.

This module uses loops, conditional statements, and direct DataFrame
modification. Transformations modify the supplied DataFrame.
"""

from typing import Mapping

import pandas as pd


NUMERICAL = "numerical"
CATEGORICAL = "categorical"
DATA_TYPES = (NUMERICAL, CATEGORICAL)


_NUMERICAL_STRATEGIES = {
    "mean", "median", "mode", "zero", "custom"
}

_CATEGORICAL_STRATEGIES = {
    "mode", "unknown", "custom"
}


# ============================================================
# 1. MISSING VALUE ANALYSIS
# ============================================================

def analyze_missing_values(dataset: pd.DataFrame) -> dict:
    """Return missing-value counts and percentages."""

    counts = dataset.isna().sum()

    percentages = (
        counts / len(dataset) * 100
        if len(dataset)
        else counts.astype(float)
    )

    result = {
        "total_missing": int(counts.sum()),
        "missing_per_column": {},
        "missing_percentage": {}
    }

    for column in dataset.columns:
        result["missing_per_column"][column] = int(counts[column])
        result["missing_percentage"][column] = percentages[column]

    return result


# ============================================================
# 2. COLUMN CLASSIFICATION
# ============================================================

def classify_column_type(series: pd.Series) -> str:
    """Classify a column as numerical or categorical."""

    if (
        pd.api.types.is_numeric_dtype(series.dtype)
        and not pd.api.types.is_bool_dtype(series.dtype)
    ):
        return NUMERICAL

    return CATEGORICAL


def get_missing_columns_by_type(dataset: pd.DataFrame) -> dict:
    """Group columns containing missing values by data type."""

    result = {
        NUMERICAL: [],
        CATEGORICAL: []
    }

    for column in dataset.columns:

        if dataset[column].isna().any():

            data_type = classify_column_type(dataset[column])

            result[data_type].append(column)

    return {
        NUMERICAL: tuple(result[NUMERICAL]),
        CATEGORICAL: tuple(result[CATEGORICAL])
    }


# ============================================================
# 3. CONFIGURATION BUILDING
# ============================================================

def build_column_configuration(
    column: str,
    data_type: str,
    strategy_info: Mapping
) -> dict:
    """Build the configuration for one column."""

    return {
        column: {
            "data_type": data_type,
            "strategy": strategy_info["strategy"],
            "custom_value": strategy_info.get("custom_value")
        }
    }


def build_global_configuration(
    missing_columns_by_type: Mapping[str, tuple | list],
    strategies_by_type: Mapping[str, Mapping]
) -> dict:
    """Build configurations using global strategy choices."""

    configuration = {}

    for data_type in DATA_TYPES:

        columns = missing_columns_by_type.get(data_type, ())

        for column in columns:

            strategy_info = strategies_by_type[data_type]

            column_config = build_column_configuration(
                column,
                data_type,
                strategy_info
            )

            configuration.update(column_config)

    return configuration


def build_column_configurations(
    column_strategies: Mapping
) -> dict:
    """Build configurations for individually configured columns."""

    configuration = {}

    for column, strategy_info in column_strategies.items():

        data_type = strategy_info["data_type"]

        column_config = build_column_configuration(
            column,
            data_type,
            strategy_info
        )

        configuration.update(column_config)

    return configuration


# ============================================================
# 4. CONFIGURATION VALIDATION
# ============================================================

def validate_configuration(
    dataset: pd.DataFrame,
    configuration: Mapping
) -> None:
    """Validate a complete batch configuration."""

    missing_columns = get_missing_columns_by_type(dataset)

    expected_columns = set(
        missing_columns[NUMERICAL] +
        missing_columns[CATEGORICAL]
    )

    configured_columns = set(configuration.keys())

    if configured_columns != expected_columns:

        missing = sorted(expected_columns - configured_columns)
        unexpected = sorted(configured_columns - expected_columns)

        raise ValueError(
            "Configuration must cover exactly the columns "
            "containing missing values. "
            f"Missing configurations: {missing}; "
            f"unexpected columns: {unexpected}."
        )

    for column, settings in configuration.items():

        actual_type = classify_column_type(dataset[column])

        declared_type = settings.get("data_type", actual_type)

        strategy = settings.get("strategy")

        if actual_type == NUMERICAL:
            allowed = _NUMERICAL_STRATEGIES
        else:
            allowed = _CATEGORICAL_STRATEGIES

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
    """Calculate a fill value."""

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
    """Fill missing values in one column by modifying the DataFrame."""

    if column not in dataset.columns:
        raise ValueError(
            f"Column '{column}' does not exist."
        )

    series = dataset[column]

    if not series.isna().any():
        return dataset

    data_type = classify_column_type(series)

    if data_type == NUMERICAL:
        allowed = _NUMERICAL_STRATEGIES
    else:
        allowed = _CATEGORICAL_STRATEGIES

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

    if (
        data_type == CATEGORICAL
        and strategy in {"unknown", "custom"}
    ):
        dataset[column] = dataset[column].astype("object")

    dataset[column] = dataset[column].fillna(value)

    return dataset


# ============================================================
# 7. BATCH COLUMN STRATEGY EXECUTION
# ============================================================

def apply_column_strategies(
    dataset: pd.DataFrame,
    column_strategies: Mapping
) -> pd.DataFrame:
    """Apply multiple column strategies sequentially."""

    validate_configuration(dataset, column_strategies)

    for column, settings in column_strategies.items():

        strategy = settings["strategy"]
        custom_value = settings.get("custom_value")

        fill_column(
            dataset,
            column,
            strategy,
            custom_value
        )

    return dataset


# ============================================================
# 8. GLOBAL CONFIGURATION EXECUTION
# ============================================================

def apply_global_configuration(
    dataset: pd.DataFrame,
    strategies_by_type: Mapping
) -> pd.DataFrame:
    """Apply one strategy to numerical columns and another to categorical."""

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
    """Remove rows or columns containing missing values."""

    if action == "remove_rows":

        dataset.dropna(axis=0, inplace=True)

    elif action == "remove_columns":

        dataset.dropna(axis=1, inplace=True)

    elif action == "remove_empty_columns":

        dataset.dropna(axis=1, how="all", inplace=True)

    else:
        raise ValueError(
            f"Unsupported global action: {action}"
        )

    return dataset