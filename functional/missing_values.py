import pandas as pd


def analyze_missing_values(dataset):

    if len(dataset) == 0:
        raise ValueError("Cannot analyze an empty dataset.")

    missing_per_column = dataset.isna().sum()

    total_missing = missing_per_column.sum()

    missing_percentage = (missing_per_column / len(dataset)) * 100

    return {
        "total_missing": int(total_missing),
        "missing_per_column": missing_per_column.to_dict(),
        "missing_percentage": missing_percentage.to_dict()
    }


def remove_missing_rows(dataset):

    return dataset.dropna(axis=0).copy()


def remove_missing_columns(dataset):

    return dataset.dropna(axis=1).copy()


def fill_numerical_missing(dataset, column, strategy, custom_value=None):

    if column not in dataset.columns:
        raise ValueError(f"Column '{column}' does not exist.")

    if strategy in ["mean", "median", "mode"]:
        if dataset[column].isna().all():
            raise ValueError(
                f"Cannot calculate {strategy} for entirely empty column '{column}'."
            )

    if strategy == "mean":
        fill_value = dataset[column].mean()

    elif strategy == "median":
        fill_value = dataset[column].median()

    elif strategy == "mode":
        fill_value = dataset[column].mode().iloc[0]

    elif strategy == "zero":
        fill_value = 0

    elif strategy == "custom":
        if custom_value is None:
            raise ValueError("A custom value must be provided.")
        fill_value = custom_value

    else:
        raise ValueError("Unsupported numerical filling strategy.")

    if pd.isna(fill_value):
        raise ValueError(
            f"Cannot determine a valid fill value for column '{column}'."
        )

    return dataset.assign(
        **{column: dataset[column].fillna(fill_value)}
    )


def fill_categorical_missing(dataset, column, strategy, custom_value=None):

    if column not in dataset.columns:
        raise ValueError(f"Column '{column}' does not exist.")

    if strategy == "mode":

        if dataset[column].isna().all():
            raise ValueError(
                f"Cannot calculate mode for entirely empty column '{column}'."
            )

        fill_value = dataset[column].mode().iloc[0]

    elif strategy == "custom":

        if custom_value is None:
            raise ValueError("A custom value must be provided.")

        fill_value = custom_value

    elif strategy == "unknown":
        fill_value = "Unknown"

    else:
        raise ValueError("Unsupported categorical filling strategy.")

    if pd.isna(fill_value):
        raise ValueError(
            f"Cannot determine a valid fill value for column '{column}'."
        )

    return dataset.assign(
        **{column: dataset[column].fillna(fill_value)}
    )


def apply_global_strategy(dataset, strategy, custom_value=None):

    numerical_columns = dataset.select_dtypes(include="number").columns

    categorical_columns = dataset.select_dtypes(exclude="number").columns

    if strategy == "remove_rows":
        return remove_missing_rows(dataset)

    elif strategy == "remove_columns":
        return remove_missing_columns(dataset)

    elif strategy == "remove_empty_columns":
        return dataset.dropna(axis=1, how="all").copy()

    elif strategy in ["mean", "median", "mode", "zero"]:

        for column in numerical_columns:

            if dataset[column].isna().any():
                dataset = fill_numerical_missing(
                    dataset, column, strategy
                )

        return dataset

    elif strategy == "categorical_mode":

        for column in categorical_columns:

            if dataset[column].isna().any():
                dataset = fill_categorical_missing(
                    dataset, column, "mode"
                )

        return dataset

    elif strategy == "unknown":

        for column in categorical_columns:

            if dataset[column].isna().any():
                dataset = fill_categorical_missing(
                    dataset, column, "unknown"
                )

        return dataset

    elif strategy == "custom":

        if custom_value is None:
            raise ValueError("A custom value must be provided.")

        for column in dataset.columns:

            if dataset[column].isna().any():
                dataset = dataset.assign(
                    **{
                        column: dataset[column].fillna(custom_value)
                    }
                )

        return dataset

    else:
        raise ValueError("Unsupported missing-value strategy.")


def apply_column_strategies(dataset, column_strategies):

    for column, strategy_info in column_strategies.items():

        if column not in dataset.columns:
            raise ValueError(f"Column '{column}' does not exist.")

        strategy = strategy_info["strategy"]
        data_type = strategy_info["data_type"]
        custom_value = strategy_info.get("custom_value")

        if data_type == "numerical":

            dataset = fill_numerical_missing(
                dataset,
                column,
                strategy,
                custom_value
            )

        elif data_type == "categorical":

            dataset = fill_categorical_missing(
                dataset,
                column,
                strategy,
                custom_value
            )

        else:
            raise ValueError(f"Unsupported data type: {data_type}")

    return dataset