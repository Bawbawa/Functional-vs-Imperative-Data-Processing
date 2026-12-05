"""Presentation helpers; printing is isolated from functional transformations."""

import pandas as pd


def display_preview(dataset):
    print("\nDataset Preview (First 5 Rows):")
    print(dataset.head(20).to_string(index=False))


def display_missing_values(report):
    print("\n========== Missing Values Report ==========")
    print(f"\nTotal Missing Values: {report['total_missing']}")
    print("\nMissing Values Per Column:")
    tuple(map(
        lambda item: print(
            f"{item[0]}: {item[1]} ({report['missing_percentage'][item[0]]:.2f}%)"
        ),
        report["missing_per_column"].items(),
    ))
    print("===========================================")


def display_affected_data(original, processed):
    """Report filled cells and removed rows/columns; does not modify either frame."""

    print("\n========== Affected Data ==========")

    shared_columns = tuple(
        column for column in original.columns
        if column in processed.columns
    )

    shared_index = original.index.intersection(processed.index)

    filled = tuple(
        (index, column, processed.loc[index, column])
        for column in shared_columns
        for index in shared_index
        if pd.isna(original.loc[index, column])
        and not pd.isna(processed.loc[index, column])
    )

    if filled:
        print("\nFilled values:")
        tuple(
            map(
                lambda item: print(
                    f"Row {item[0] + 1}, column '{item[1]}' -> {item[2]}"
                ),
                filled
            )
        )
    else:
        print("\nNo missing cells were filled.")

    removed_rows = original.index.difference(processed.index)

    removed_columns = tuple(
        column for column in original.columns
        if column not in processed.columns
    )

    if len(removed_rows):
        print(f"\nRemoved rows: {(removed_rows + 1).tolist()}")

    if removed_columns:
        print(f"\nRemoved columns: {list(removed_columns)}")

    if not len(removed_rows) and not removed_columns and not filled:
        print("No rows, columns, or values were changed.")

    print("===================================")


def display_transformation_report(before, after):
    """Report rows filtered out and columns added by the transformation."""

    print("\n========== Transformation Report ==========")

    removed_rows = before.index.difference(after.index)

    added_columns = tuple(
        column for column in after.columns
        if column not in before.columns
    )

    print(f"Rows before: {len(before)}  |  Rows after: {len(after)}")

    print(
        f"Filtered-out rows: {(removed_rows + 1).tolist()}"
        if len(removed_rows)
        else "Filtered-out rows: none"
    )

    print(
        f"Computed columns: {list(added_columns)}"
        if added_columns
        else "Computed columns: none"
    )

    print("===========================================")


def display_aggregation(aggregated):
    print("\n========== Aggregated Data ==========")

    print(
        aggregated.to_string(index=False)
        if not aggregated.empty
        else "No groups to aggregate."
    )

    print("=====================================")
