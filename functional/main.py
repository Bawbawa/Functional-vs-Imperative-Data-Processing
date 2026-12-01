from prompts import (
    get_dataset_path,
    confirm_format,
    select_sqlite_table,
    confirm_table,
    confirm_dataset_contents,
    select_missing_strategy,
    select_global_strategy,
    configure_columns,
    get_custom_value
)

from schema import validate_path, detect_format

from loaders import get_sqlite_tables, load_dataset

from output import display_preview, display_missing_values

from missing_values import (
    analyze_missing_values,
    apply_global_strategy,
    apply_column_strategies
)


def main():

    while True:

        try:
            # Get dataset path
            path = get_dataset_path()

            # Validate path
            dataset_path = validate_path(path)

            # Detect format
            file_format = detect_format(dataset_path)

            # Confirm detected format
            if confirm_format(file_format):

                print("\nFormat confirmed successfully!")

                selected_table = None

                # SQLite table discovery
                if file_format == "sqlite":

                    tables = get_sqlite_tables(dataset_path)

                    if not tables:
                        print("No tables found in this database.")
                        continue

                    while True:

                        selected_table = select_sqlite_table(tables)

                        if confirm_table(selected_table):
                            break

                    print(
                        f"\nTable '{selected_table}' confirmed successfully!"
                    )

                # Load dataset
                dataset = load_dataset(
                    dataset_path,
                    file_format,
                    selected_table
                )

                # Display first 5 rows
                display_preview(dataset)

                # Confirm dataset contents
                if confirm_dataset_contents():

                    print("\nDataset contents confirmed successfully!")

                    # ==================================
                    # Missing Data Analysis
                    # ==================================

                    report = analyze_missing_values(dataset)

                    display_missing_values(report)

                    # Check whether missing values exist
                    if report["total_missing"] > 0:

                        # Select handling approach
                        handling_type = select_missing_strategy()

                        if handling_type == "global":

                            # Select global strategy
                            strategy = select_global_strategy()

                            custom_value = None

                            if strategy == "custom":
                                custom_value = get_custom_value()

                            # Apply global strategy
                            cleaned_dataset = apply_global_strategy(
                                dataset,
                                strategy,
                                custom_value
                            )

                        else:

                            # Configure each column
                            column_strategies = configure_columns(dataset)

                            # Apply per-column strategies
                            cleaned_dataset = apply_column_strategies(
                                dataset,
                                column_strategies
                            )

                        # Replace original dataset with cleaned dataset
                        dataset = cleaned_dataset

                        # ==================================
                        # Final Missing Data Analysis
                        # ==================================

                        print("\nMissing Data Handling Completed!")

                        if len(dataset) > 0:

                            final_report = analyze_missing_values(dataset)

                            display_missing_values(final_report)

                        else:
                            print(
                                "\nAll rows were removed. "
                                "The resulting dataset is empty."
                            )

                    else:
                        print("\nNo missing values found. No handling required.")

                    # Display cleaned dataset
                    print("\n========== Processed Dataset ==========")
                    display_preview(dataset)

                    print("\nDataset processing completed successfully!")

                    break

                else:
                    print("\nDataset contents rejected. Please try again.")
                    continue

            print("\nPlease enter the dataset path again.")

        except (FileNotFoundError, ValueError) as error:
            print(f"\nERROR: {error}")
            print("Please try again.")


if __name__ == "__main__":
    main()