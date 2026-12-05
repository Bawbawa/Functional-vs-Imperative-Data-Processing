"""Console output helpers for the imperative data-processing pipeline."""

import pandas as pd


def display_preview(dataset):
    """Print a concise preview and basic shape information."""
    print("\n========== Dataset Preview ==========")
    print(dataset.head())
    print(f"\nRows: {len(dataset)}")
    print(f"Columns: {len(dataset.columns)}")


def display_missing_values(report):
    """Display the missing-value analysis returned by analyze_missing_values."""
    print("\n========== Missing Values Report ==========")

    if not report:
        print("No missing-value information available.")
        return

    total_missing = report.get("total_missing", 0)
    print(f"Total missing values: {total_missing}")

    # Display the remaining report fields without assuming a particular
    # internal representation for each analysis result.
    for key, value in report.items():
        if key == "total_missing":
            continue

        label = str(key).replace("_", " ").title()
        print(f"\n{label}:")

        if isinstance(value, pd.Series):
            print(value.to_string())
        elif isinstance(value, pd.DataFrame):
            print(value.to_string())
        elif isinstance(value, dict):
            if value:
                for item, count in value.items():
                    print(f"  {item}: {count}")
            else:
                print("  None")
        elif isinstance(value, (list, tuple, set)):
            if value:
                for item in value:
                    print(f"  {item}")
            else:
                print("  None")
        else:
            print(f"  {value}")


def display_affected_data(original, processed):
    """Report changed rows, columns, and values after processing."""
    print("\n========== Processing Changes ==========")

    original_columns = list(original.columns)
    processed_columns = list(processed.columns)

    removed_columns = []
    for column in original_columns:
        if column not in processed_columns:
            removed_columns.append(column)

    added_columns = []
    for column in processed_columns:
        if column not in original_columns:
            added_columns.append(column)

    if removed_columns:
        print(f"Removed columns: {removed_columns}")
    else:
        print("Removed columns: None")

    if added_columns:
        print(f"Added columns: {added_columns}")
    else:
        print("Added columns: None")

    original_indexes = set(original.index)
    processed_indexes = set(processed.index)

    removed_rows = sorted(original_indexes - processed_indexes, key=str)
    added_rows = sorted(processed_indexes - original_indexes, key=str)

    if removed_rows:
        print(f"Removed row indices: {removed_rows}")
    else:
        print("Removed row indices: None")

    if added_rows:
        print(f"Added row indices: {added_rows}")
    else:
        print("Added row indices: None")

    # Compare cells only where both the column and index still exist.
    shared_columns = []
    for column in original_columns:
        if column in processed_columns:
            shared_columns.append(column)

    shared_indexes = []
    for index in original.index:
        if index in processed.index:
            shared_indexes.append(index)

    changed_cells = []

    for index in shared_indexes:
        for column in shared_columns:
            old_value = original.at[index, column]
            new_value = processed.at[index, column]

            old_missing = pd.isna(old_value)
            new_missing = pd.isna(new_value)

            if old_missing and not new_missing:
                changed_cells.append((index, column, new_value))

    if changed_cells:
        print("\nFilled missing values:")
        for index, column, value in changed_cells:
            print(f"  Row index {index}, column '{column}': {value}")
    else:
        print("\nFilled missing values: None")


def display_transformation_report(before, after):
    """Report rows filtered out and columns added by the transformation."""
    print("\n========== Transformation Report ==========")
    print(f"Rows before: {len(before)}  |  Rows after: {len(after)}")

    removed_rows = []
    for index in before.index:
        if index not in after.index:
            removed_rows.append(index)

    if removed_rows:
        print(f"Filtered-out row indices: {removed_rows}")
    else:
        print("Filtered-out row indices: None")

    added_columns = []
    for column in after.columns:
        if column not in before.columns:
            added_columns.append(column)

    if added_columns:
        print(f"Computed columns: {added_columns}")
    else:
        print("Computed columns: None")


def display_aggregation(aggregated):
    print("\n========== Aggregated Data ==========")
    if aggregated.empty:
        print("No groups to aggregate.")
    else:
        print(aggregated.to_string(index=False))
