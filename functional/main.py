"""Thin interactive coordinator for the functional data-processing pipeline."""
import sqlite3
try:
    from .prompts import (
        get_dataset_path, confirm_format, select_sqlite_table, confirm_table,
        confirm_dataset_contents, select_missing_strategy, select_global_action,
        configure_global_strategies, configure_columns, display_configuration,
        confirm_configuration, select_after_rejection, confirm_save,
        confirm_standardization, confirm_transformation, configure_filters,
        configure_computed_columns, configure_aggregation,
        display_transformation_spec, confirm_transformation_spec,
        confirm_save_aggregation
    )
    from .schema import validate_path, detect_format
    from .loaders import get_sqlite_tables, load_dataset
    from .output import (
        display_preview,
        display_missing_values,
        display_affected_data,
        display_transformation_report,
        display_aggregation,
    )
    from .missing_values import (
        analyze_missing_values,
        get_missing_columns_by_type,
        build_global_configuration,
        build_column_configurations,
        apply_global_action,
        apply_column_strategies,
    )
    from .saver import build_output_path, save_dataset
    from .standardization import standardize_dataset
    from .transform import (
        transform_dataset, compute_columns, parse_condition_value,
        is_numeric_column,
    )

except ImportError:
    from prompts import (
        get_dataset_path, confirm_format, select_sqlite_table, confirm_table,
        confirm_dataset_contents, select_missing_strategy, select_global_action,
        configure_global_strategies, configure_columns, display_configuration,
        confirm_configuration, select_after_rejection, confirm_save,
        confirm_standardization, confirm_transformation, configure_filters,
        configure_computed_columns, configure_aggregation,
        display_transformation_spec, confirm_transformation_spec,
        confirm_save_aggregation
    )
    from schema import validate_path, detect_format
    from loaders import get_sqlite_tables, load_dataset
    from output import (
        display_preview,
        display_missing_values,
        display_affected_data,
        display_transformation_report,
        display_aggregation,
    )
    from missing_values import (
        analyze_missing_values,
        get_missing_columns_by_type,
        build_global_configuration,
        build_column_configurations,
        apply_global_action,
        apply_column_strategies,
    )
    from saver import build_output_path, save_dataset
    from standardization import standardize_dataset
    from transform import (
        transform_dataset, compute_columns, parse_condition_value,
        is_numeric_column,
    )

def configure_and_process(dataset):
    """Coordinate prompts and invoke the pure processing functions."""

    while True:

        handling_type = select_missing_strategy()

        if handling_type == "global":

            action = select_global_action()

            # Removal operations do not require column configurations.
            if action != "fill":

                print(
                    f"\nSelected operation: "
                    f"{action.replace('_', ' ').title()}"
                )

                if confirm_configuration():
                    return apply_global_action(dataset, action)

                if select_after_rejection() == "2":
                    return None

                continue

            # Collect missing columns and configure each affected data type.
            missing_by_type = get_missing_columns_by_type(dataset)

            type_choices = configure_global_strategies(
                missing_by_type
            )

            # Expand global choices into per-column configurations.
            configuration = build_global_configuration(
                missing_by_type,
                type_choices
            )

        else:

            missing_by_type = get_missing_columns_by_type(dataset)

            # Collect all column choices before processing.
            raw_configuration = configure_columns(
                missing_by_type
            )

            # Normalize per-column configurations using the shared builder.
            configuration = build_column_configurations(
                raw_configuration
            )

        # Both configuration modes use the same summary and confirmation.
        display_configuration(configuration)

        if confirm_configuration():

            return apply_column_strategies(
                dataset,
                configuration
            )

        if select_after_rejection() == "2":
            return None


def configure_transformation(dataset):
    """
    Collect a transformation specification through prompts, then run the
    pure transformation stage. Returns (transformed, aggregated) or None.
    """

    while True:

        filters = configure_filters(dataset, parse_condition_value)

        computed_columns = configure_computed_columns(
            dataset,
            is_numeric_column
        )

        # Offer computed columns as aggregation targets as well.
        aggregation = configure_aggregation(
            compute_columns(dataset, computed_columns),
            is_numeric_column
        )

        spec = {
            "filters": filters,
            "computed_columns": computed_columns,
            "aggregation": aggregation,
        }

        display_transformation_spec(spec)

        if confirm_transformation_spec():
            return transform_dataset(dataset, spec)

        print("\nTransformation not applied.")

        if not confirm_transformation():
            return None


def main():
    """Run the interactive application and save processed results."""
    while True:
        try:
            dataset_path = validate_path(get_dataset_path())
            file_format = detect_format(dataset_path)

            if not confirm_format(file_format):
                print("\nPlease enter the dataset path again.")
                continue

            selected_table = None

            if file_format == "sqlite":
                tables = get_sqlite_tables(dataset_path)

                if not tables:
                    print("No tables found in this database.")
                    continue

                selected_table = select_sqlite_table(tables)

                if not confirm_table(selected_table):
                    print("Please select the table again.")
                    continue

            dataset = load_dataset(
                dataset_path,
                file_format,
                selected_table
            )

            if dataset.empty:
                print("\nThe selected dataset contains no rows. Please choose another dataset.")
                continue

            display_preview(dataset)

            if not confirm_dataset_contents():
                print("\nDataset contents rejected. Please try again.")
                continue

            original_dataset = dataset.copy(deep=True)

            # ==========================================
            # DATA STANDARDIZATION
            # ==========================================

            if confirm_standardization():
                dataset = standardize_dataset(dataset)
                print("\nData standardization completed!")

                print("\n========== Standardized Dataset ==========")
                display_preview(dataset)

            else:
                print("\nData standardization skipped.")

            initial_report = analyze_missing_values(dataset)
            display_missing_values(initial_report)

            if initial_report["total_missing"]:
                processed = configure_and_process(dataset)

                if processed is None:
                    print("\nMissing-data handling cancelled.")
                    continue

                dataset = processed

                print("\nMissing data handling completed!")

            else:
                print("\nNo missing values found. No handling required.")

            # ==========================================
            # PREVIEW AFTER MISSING DATA HANDLING
            # ==========================================

            print("\n========== Dataset After Missing Data Handling ==========")
            display_preview(dataset)

            display_missing_values(analyze_missing_values(dataset))

            display_affected_data(original_dataset, dataset)

            # ==========================================
            # DATA TRANSFORMATION
            # ==========================================

            aggregated = None

            transformation = (
                configure_transformation(dataset)
                if confirm_transformation()
                else None
            )

            if transformation is None:
                print("\nData transformation skipped.")

            else:
                transformed, aggregated = transformation

                display_transformation_report(dataset, transformed)

                dataset = transformed

                print("\n========== Transformed Dataset ==========")
                display_preview(dataset)

                if aggregated is not None:
                    display_aggregation(aggregated)

            # Generate a separate output path.
            output_path = build_output_path(dataset_path)

            # Ask before writing the processed dataset.
            if confirm_save(output_path):
                saved_path = save_dataset(
                    dataset,
                    output_path,
                    file_format,
                    selected_table
                )

                print("\nDataset saved successfully!")
                print(f"Saved location: {saved_path}")

            else:
                print("\nDataset was not saved.")
                print("The original file remains unchanged.")

            if aggregated is not None:
                aggregation_path = build_output_path(
                    dataset_path,
                    "aggregated"
                )

                if confirm_save_aggregation(aggregation_path):
                    saved_path = save_dataset(
                        aggregated,
                        aggregation_path,
                        file_format,
                        f"{selected_table}_aggregated" if selected_table else None
                    )

                    print("\nAggregated data saved successfully!")
                    print(f"Saved location: {saved_path}")

            print("\nDataset processing completed successfully!")
            break

        except (FileNotFoundError, ValueError, OSError, sqlite3.Error) as error:
            print(f"\nERROR: {error}")
            print("Please try again.")


if __name__ == "__main__":
    main()
